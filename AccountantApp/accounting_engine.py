# accounting_engine.py

# --- PART 1: The Classification Dictionary (Hard-Coded Rules) ---
ACCOUNT_MAP = {
    # Trading Account
    "opening stock": "trading_dr",
    "purchases": "trading_dr",
    "wages": "trading_dr",
    "carriage inward": "trading_dr",
    "manufacturing exp": "trading_dr",
    "fuel/power": "trading_dr",
    "factory rent": "trading_dr",
    "sales": "trading_cr",
    "closing stock": "trading_cr", 
    
    # Profit & Loss Account
    "salaries": "pnl_dr",
    "rent": "pnl_dr",
    "rates": "pnl_dr",
    "insurance": "pnl_dr",
    "printing/stationery": "pnl_dr",
    "bad debts": "pnl_dr",
    "depreciation": "pnl_dr",
    "discount allowed": "pnl_dr",
    "interest on loan": "pnl_dr",
    "carriage outward": "pnl_dr",
    "discount received": "pnl_cr",
    "commission received": "pnl_cr",
    "rent received": "pnl_cr",
    "interest received": "pnl_cr",
    "provision for bad debts": "pnl_cr",

    # Balance Sheet - Assets
    "cash": "asset",
    "bank": "asset",
    "debtors": "asset",
    "furniture": "asset",
    "machinery": "asset",
    "land": "asset",
    "building": "asset",
    "goodwill": "asset",
    
    # Balance Sheet - Liabilities
    "creditors": "liability",
    "bank overdraft": "liability",
    "loans": "liability",
    "capital": "capital",
    "drawings": "drawings"
}

def normalize_key(item_name):
    """Helper: Cleans up text (e.g. '  WaGes ' -> 'wages')"""
    return item_name.strip().lower()

# --- PART 2: Data Sanitation ---

def validate_trial_balance(ledger_items):
    """Checks if Debits == Credits"""
    total_dr = sum(item['dr'] for item in ledger_items)
    total_cr = sum(item['cr'] for item in ledger_items)
    
    if abs(total_dr - total_cr) > 0.01:
        return {
            "valid": False, 
            "message": f"STOP! Trial Balance mismatch. Debits: {total_dr}, Credits: {total_cr}"
        }
    return {"valid": True, "message": "Trial Balance Matches."}

def process_returns(ledger_items):
    """Handles Return Inward and Return Outward automatically"""
    temp_map = {normalize_key(i['item']): i for i in ledger_items}
    
    # Return Inward (Subtract from Sales)
    if "return inward" in temp_map and "sales" in temp_map:
        return_amt = temp_map["return inward"]['dr']
        temp_map["sales"]['cr'] -= return_amt
        ledger_items = [i for i in ledger_items if normalize_key(i['item']) != "return inward"] 

    # Return Outward (Subtract from Purchases)
    if "return outward" in temp_map and "purchases" in temp_map:
        return_amt = temp_map["return outward"]['cr']
        temp_map["purchases"]['dr'] -= return_amt
        ledger_items = [i for i in ledger_items if normalize_key(i['item']) != "return outward"] 

    return ledger_items

# --- PART 3: The Adjustment Engine & Processor ---

def calculate_final_accounts(ledger_items, adjustments):
    """The Factory: Takes Data -> Returns Tables"""
    
    financials = {
        "trading_dr": {}, "trading_cr": {},
        "pnl_dr": {}, "pnl_cr": {},
        "assets": {}, "liabilities": {},
        "capital_account": {"capital": 0, "drawings": 0, "net_profit": 0}
    }

    # 1. Fill buckets from Trial Balance
    for item in ledger_items:
        name = normalize_key(item['item'])
        category = ACCOUNT_MAP.get(name)
        
        if category:
            if category == "capital":
                financials["capital_account"]["capital"] = item['cr']
            elif category == "drawings":
                financials["capital_account"]["drawings"] = item['dr']
            elif category == "asset":
                financials["assets"][name] = item['dr']
            elif category == "liability":
                financials["liabilities"][name] = item['cr']
            elif category in financials:
                val = item['dr'] if item['dr'] > 0 else item['cr']
                financials[category][name] = val

    # 2. Apply Adjustments (Dual Entry)
    for adj in adjustments:
        adj_type = adj['type']
        amount = float(adj['amount'])
        target = normalize_key(adj.get('target_name', ''))

        if adj_type == "closing_stock":
            financials["trading_cr"]["closing stock"] = amount
            financials["assets"]["closing stock"] = amount

        elif adj_type == "depreciation":
            financials["pnl_dr"][f"depreciation on {target}"] = amount
            if target in financials["assets"]:
                financials["assets"][target] -= amount

        elif adj_type == "outstanding":
            if target in financials["trading_dr"]:
                financials["trading_dr"][target] += amount
            elif target in financials["pnl_dr"]:
                financials["pnl_dr"][target] += amount
            financials["liabilities"][f"outstanding {target}"] = amount

        elif adj_type == "prepaid":
            if target in financials["pnl_dr"]:
                financials["pnl_dr"][target] -= amount
            financials["assets"][f"prepaid {target}"] = amount

    # 3. Calculate Profits
    gross_profit = sum(financials["trading_cr"].values()) - sum(financials["trading_dr"].values())
    
    if gross_profit >= 0:
        financials["pnl_cr"]["gross profit"] = gross_profit
    else:
        financials["pnl_dr"]["gross loss"] = abs(gross_profit)

    net_profit = sum(financials["pnl_cr"].values()) - sum(financials["pnl_dr"].values())
    financials["capital_account"]["net_profit"] = net_profit

    # 4. Final Balance Sheet
    closing_capital = (financials["capital_account"]["capital"] 
                       + net_profit 
                       - financials["capital_account"]["drawings"])
    
    financials["liabilities"]["capital"] = closing_capital

    total_assets = sum(financials["assets"].values())
    total_liabilities = sum(financials["liabilities"].values())

    return {
        "trading_account": {"dr": financials["trading_dr"], "cr": financials["trading_cr"], "gp": gross_profit},
        "pnl_account": {"dr": financials["pnl_dr"], "cr": financials["pnl_cr"], "np": net_profit},
        "balance_sheet": {"assets": financials["assets"], "liabilities": financials["liabilities"]},
        "totals": {"assets": total_assets, "liabilities": total_liabilities},
        "is_balanced": abs(total_assets - total_liabilities) < 1.0
    }

# --- PART 4: The Financial Analyst (NEW!) ---

def get_financial_analysis(results):
    """
    Analyses the results and provides text feedback for the investor.
    """
    analysis = []
    
    # 1. Solvency Check
    assets = results['totals']['assets']
    liabilities = results['totals']['liabilities']
    
    ratio = assets / liabilities if liabilities > 0 else 2.0
    
    if ratio < 1:
        analysis.append("🔴 Critical Risk: You have more immediate bills than assets. You are at risk of insolvency.")
    elif ratio > 2:
        analysis.append("🟢 Healthy: Your liquidity is strong. You have a good safety cushion.")
    else:
        analysis.append("🟡 Warning: Your cash cushion is thin. Monitor your cash flow carefully.")

    # 2. Profit Margin Check
    sales = results['trading_account']['cr'].get('sales', 0)
    net_profit = results['pnl_account']['np']
    
    if sales > 0:
        np_margin = (net_profit / sales) * 100
        if np_margin < 10:
            analysis.append(f"📉 Low Margin ({np_margin:.1f}%): Expenses are high compared to sales. Review overheads.")
        else:
            analysis.append(f"💰 Strong Profitability: You are keeping {np_margin:.1f}% of every sale as profit.")

    # 3. Dead Stock Check
    closing_stock = results['balance_sheet']['assets'].get('closing stock', 0)
    if sales > 0 and closing_stock > (sales * 0.5):
        analysis.append("⚠️ Inventory Alert: You are holding too much unsold stock. This ties up cash.")

    return analysis