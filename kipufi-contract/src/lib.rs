#![no_std]

use soroban_sdk::{
    contract, contractimpl, contracttype,
    token, Address, Env, Map, String, Vec, log,
};

// ─── ERRORES como constantes simples ─────────────────────────────────────────
// soroban-sdk v20 no soporta Result<T, CustomError> en funciones publicas
// Usamos panic! directo con mensaje de texto
fn require(condition: bool, msg: &'static str) {
    if !condition {
        panic!("{}", msg);
    }
}

// ─── TIPOS ────────────────────────────────────────────────────────────────────
#[contracttype]
#[derive(Clone)]
pub struct VaultInfo {
    pub name: String,
    pub admin: Address,
    pub token: Address,
    pub total_deposited: i128,
    pub total_yield: i128,
    pub member_count: u32,
    pub expense_count: u32,
    pub is_locked: bool,
}

#[contracttype]
#[derive(Clone)]
pub struct Member {
    pub address: Address,
    pub deposited: i128,
    pub net_balance: i128,
    pub total_paid: i128,
}

#[contracttype]
#[derive(Clone)]
pub struct Expense {
    pub id: u32,
    pub description: String,
    pub paid_by: Address,
    pub total_amount: i128,
    pub timestamp: u64,
    pub split_count: u32,
}

#[contracttype]
#[derive(Clone)]
pub struct Settlement {
    pub from: Address,
    pub to: Address,
    pub amount: i128,
}

// ─── STORAGE KEYS ─────────────────────────────────────────────────────────────
#[contracttype]
pub enum DataKey {
    Vault,
    Member(Address),
    Expense(u32),
    MemberList,
}

const MAX_MEMBERS: u32 = 10;
const DUST: i128 = 100_000; // 0.01 USDC minimo

// ─── CONTRATO ─────────────────────────────────────────────────────────────────
#[contract]
pub struct KipuFiContract;

#[contractimpl]
impl KipuFiContract {

    // ── INICIALIZAR ───────────────────────────────────────────────────────────
    pub fn initialize(env: Env, admin: Address, token: Address, vault_name: String) {
        require(!env.storage().instance().has(&DataKey::Vault), "already_initialized");
        admin.require_auth();

        let vault = VaultInfo {
            name: vault_name,
            admin: admin.clone(),
            token,
            total_deposited: 0,
            total_yield: 0,
            member_count: 0,
            expense_count: 0,
            is_locked: false,
        };
        env.storage().instance().set(&DataKey::Vault, &vault);
        env.storage().instance().set(&DataKey::MemberList, &Vec::<Address>::new(&env));
        Self::add_member_internal(&env, admin);
    }

    // ── AGREGAR MIEMBRO ───────────────────────────────────────────────────────
    pub fn add_member(env: Env, admin: Address, new_member: Address) {
        admin.require_auth();
        let vault: VaultInfo = env.storage().instance().get(&DataKey::Vault).expect("not_initialized");
        require(vault.admin == admin, "unauthorized");
        require(vault.member_count < MAX_MEMBERS, "max_members_reached");
        require(!env.storage().persistent().has(&DataKey::Member(new_member.clone())), "already_member");
        Self::add_member_internal(&env, new_member);
    }

    // ── DEPOSITAR ─────────────────────────────────────────────────────────────
    pub fn deposit(env: Env, depositor: Address, amount: i128) {
        depositor.require_auth();
        require(amount > 0, "invalid_amount");

        let mut vault: VaultInfo = env.storage().instance().get(&DataKey::Vault).expect("not_initialized");
        let mut member: Member = env.storage().persistent()
            .get(&DataKey::Member(depositor.clone())).expect("not_member");

        let token_client = token::Client::new(&env, &vault.token);
        token_client.transfer(&depositor, &env.current_contract_address(), &amount);

        member.deposited += amount;
        vault.total_deposited += amount;
        env.storage().persistent().set(&DataKey::Member(depositor), &member);
        env.storage().instance().set(&DataKey::Vault, &vault);
    }

    // ── REGISTRAR GASTO ───────────────────────────────────────────────────────
    pub fn record_expense(env: Env, paid_by: Address, amount: i128, description: String) {
        paid_by.require_auth();
        require(amount > 0, "invalid_amount");

        let mut vault: VaultInfo = env.storage().instance().get(&DataKey::Vault).expect("not_initialized");
        let mut payer: Member = env.storage().persistent()
            .get(&DataKey::Member(paid_by.clone())).expect("not_member");

        let member_list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(&env));

        let n = member_list.len() as i128;
        require(n > 0, "no_members");

        let share = amount / n;
        let remainder = amount - (share * n);

        // Pagador recibe credito por las partes de los demas
        payer.net_balance += amount - share - remainder;
        payer.total_paid += amount;
        env.storage().persistent().set(&DataKey::Member(paid_by.clone()), &payer);

        // Los demas adquieren deuda
        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            if addr == paid_by { continue; }
            let mut m: Member = env.storage().persistent()
                .get(&DataKey::Member(addr.clone())).expect("not_member");
            m.net_balance -= share;
            env.storage().persistent().set(&DataKey::Member(addr), &m);
        }

        let expense = Expense {
            id: vault.expense_count,
            description,
            paid_by,
            total_amount: amount,
            timestamp: env.ledger().timestamp(),
            split_count: member_list.len(),
        };
        env.storage().persistent().set(&DataKey::Expense(vault.expense_count), &expense);
        vault.expense_count += 1;
        env.storage().instance().set(&DataKey::Vault, &vault);
    }

    // ── LIQUIDAR (corazon del producto) ───────────────────────────────────────
    pub fn settle(env: Env, caller: Address) -> Vec<Settlement> {
        caller.require_auth();

        let mut vault: VaultInfo = env.storage().instance().get(&DataKey::Vault).expect("not_initialized");
        require(!vault.is_locked, "vault_locked");

        // Re-entrancy guard
        vault.is_locked = true;
        env.storage().instance().set(&DataKey::Vault, &vault);

        let member_list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(&env));

        // Separar acreedores y deudores
        let mut creditors: Vec<(Address, i128)> = Vec::new(&env);
        let mut debtors:   Vec<(Address, i128)> = Vec::new(&env);

        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            let m: Member = env.storage().persistent()
                .get(&DataKey::Member(addr.clone())).expect("not_member");
            if m.net_balance > 0      { creditors.push_back((addr, m.net_balance)); }
            else if m.net_balance < 0 { debtors.push_back((addr, -m.net_balance)); }
        }

        // Algoritmo greedy de minimizacion de transferencias
        let mut settlements: Vec<Settlement> = Vec::new(&env);
        let token_client = token::Client::new(&env, &vault.token);
        let mut cred_map: Map<Address, i128> = Map::new(&env);
        let mut debt_map: Map<Address, i128> = Map::new(&env);

        for i in 0..creditors.len() { let (a,b) = creditors.get(i).unwrap(); cred_map.set(a,b); }
        for i in 0..debtors.len()   { let (a,b) = debtors.get(i).unwrap();   debt_map.set(a,b); }

        let debt_keys = debt_map.keys();
        for di in 0..debt_keys.len() {
            let debtor_addr = debt_keys.get(di).unwrap();
            let mut debtor_owes = debt_map.get(debtor_addr.clone()).unwrap_or(0);
            if debtor_owes == 0 { continue; }

            let cred_keys = cred_map.keys();
            for ci in 0..cred_keys.len() {
                if debtor_owes == 0 { break; }
                let creditor_addr = cred_keys.get(ci).unwrap();
                let creditor_has  = cred_map.get(creditor_addr.clone()).unwrap_or(0);
                if creditor_has == 0 { continue; }

                let t = if debtor_owes <= creditor_has { debtor_owes } else { creditor_has };
                if t >= DUST {
                    token_client.transfer(&env.current_contract_address(), &creditor_addr, &t);
                    settlements.push_back(Settlement {
                        from: debtor_addr.clone(),
                        to:   creditor_addr.clone(),
                        amount: t,
                    });
                }
                debtor_owes -= t;
                cred_map.set(creditor_addr, creditor_has - t);
            }
            debt_map.set(debtor_addr.clone(), debtor_owes);
        }

        // Resetear balances a 0
        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            let mut m: Member = env.storage().persistent()
                .get(&DataKey::Member(addr.clone())).expect("not_member");
            m.net_balance = 0;
            env.storage().persistent().set(&DataKey::Member(addr), &m);
        }

        vault.is_locked = false;
        env.storage().instance().set(&DataKey::Vault, &vault);
        log!(&env, "Settlement complete");
        settlements
    }

    // ── PREVIEW (sin ejecutar) ────────────────────────────────────────────────
    pub fn preview_settlement(env: Env) -> Vec<Settlement> {
        let member_list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(&env));

        let mut creditors: Vec<(Address, i128)> = Vec::new(&env);
        let mut debtors:   Vec<(Address, i128)> = Vec::new(&env);

        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            if let Some(m) = env.storage().persistent()
                .get::<DataKey, Member>(&DataKey::Member(addr.clone()))
            {
                if m.net_balance > 0      { creditors.push_back((addr, m.net_balance)); }
                else if m.net_balance < 0 { debtors.push_back((addr, -m.net_balance)); }
            }
        }

        let mut plan: Vec<Settlement> = Vec::new(&env);
        let mut cred_map: Map<Address, i128> = Map::new(&env);
        let mut debt_map: Map<Address, i128> = Map::new(&env);

        for i in 0..creditors.len() { let (a,b) = creditors.get(i).unwrap(); cred_map.set(a,b); }
        for i in 0..debtors.len()   { let (a,b) = debtors.get(i).unwrap();   debt_map.set(a,b); }

        let debt_keys = debt_map.keys();
        for di in 0..debt_keys.len() {
            let debtor_addr = debt_keys.get(di).unwrap();
            let mut debtor_owes = debt_map.get(debtor_addr.clone()).unwrap_or(0);
            let cred_keys = cred_map.keys();
            for ci in 0..cred_keys.len() {
                if debtor_owes == 0 { break; }
                let creditor_addr = cred_keys.get(ci).unwrap();
                let creditor_has  = cred_map.get(creditor_addr.clone()).unwrap_or(0);
                if creditor_has == 0 { continue; }
                let t = if debtor_owes <= creditor_has { debtor_owes } else { creditor_has };
                if t >= DUST {
                    plan.push_back(Settlement {
                        from: debtor_addr.clone(),
                        to:   creditor_addr.clone(),
                        amount: t,
                    });
                }
                debtor_owes -= t;
                cred_map.set(creditor_addr, creditor_has - t);
            }
        }
        plan
    }

    // ── YIELD ─────────────────────────────────────────────────────────────────
    pub fn add_yield(env: Env, caller: Address, yield_amount: i128) {
        caller.require_auth();
        let mut vault: VaultInfo = env.storage().instance().get(&DataKey::Vault).expect("not_initialized");
        require(vault.admin == caller,       "unauthorized");
        require(yield_amount > 0,            "invalid_amount");
        require(vault.total_deposited > 0,   "zero_balance");

        let member_list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(&env));

        let mut distributed: i128 = 0;
        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            if let Some(mut m) = env.storage().persistent()
                .get::<DataKey, Member>(&DataKey::Member(addr.clone()))
            {
                if m.deposited > 0 {
                    let share = (yield_amount * m.deposited) / vault.total_deposited;
                    m.net_balance += share;
                    distributed   += share;
                    env.storage().persistent().set(&DataKey::Member(addr), &m);
                }
            }
        }
        vault.total_yield += distributed;
        env.storage().instance().set(&DataKey::Vault, &vault);
    }

    // ── QUERIES ───────────────────────────────────────────────────────────────
    pub fn get_vault(env: Env) -> VaultInfo {
        env.storage().instance().get(&DataKey::Vault).expect("not_initialized")
    }

    pub fn get_member(env: Env, address: Address) -> Member {
        env.storage().persistent().get(&DataKey::Member(address)).expect("not_member")
    }

    pub fn get_all_members(env: Env) -> Vec<Member> {
        let member_list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(&env));
        let mut result: Vec<Member> = Vec::new(&env);
        for i in 0..member_list.len() {
            let addr = member_list.get(i).unwrap();
            if let Some(m) = env.storage().persistent()
                .get::<DataKey, Member>(&DataKey::Member(addr))
            {
                result.push_back(m);
            }
        }
        result
    }

    pub fn get_expense(env: Env, expense_id: u32) -> Expense {
        env.storage().persistent()
            .get(&DataKey::Expense(expense_id)).expect("expense_not_found")
    }

    // ── HELPER INTERNO ────────────────────────────────────────────────────────
    fn add_member_internal(env: &Env, address: Address) {
        let member = Member {
            address: address.clone(),
            deposited: 0,
            net_balance: 0,
            total_paid: 0,
        };
        env.storage().persistent().set(&DataKey::Member(address.clone()), &member);

        let mut list: Vec<Address> = env.storage().instance()
            .get(&DataKey::MemberList).unwrap_or_else(|| Vec::new(env));
        list.push_back(address);
        env.storage().instance().set(&DataKey::MemberList, &list);

        let mut vault: VaultInfo = env.storage().instance()
            .get(&DataKey::Vault).expect("not_initialized");
        vault.member_count += 1;
        env.storage().instance().set(&DataKey::Vault, &vault);
    }
}