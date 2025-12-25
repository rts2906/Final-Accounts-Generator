from flask import Flask, render_template, request, jsonify
# We import the new 'get_financial_analysis' function here so the app knows it exists!
from accounting_engine import calculate_final_accounts, validate_trial_balance, process_returns, get_financial_analysis

app = Flask(__name__)

# Route 1: The Front Door
@app.route('/')
def home():
    return render_template('index.html')

# Route 2: The Order Taker (API)
@app.route('/api/calculate', methods=['POST'])
def calculate():
    # 1. Get the data from the website
    data = request.json
    ledger = data.get('ledger', [])
    adjustments = data.get('adjustments', [])
    
    # 2. Sanitize the data (Handle Returns automatically)
    ledger = process_returns(ledger)
    
    # 3. Check if Debits == Credits
    validation = validate_trial_balance(ledger)
    if not validation['valid']:
        return jsonify({"error": validation['message']}), 400

    # 4. Run the Calculation Factory
    try:
        # Calculate the numbers
        results = calculate_final_accounts(ledger, adjustments)
        
        # *** NEW STEP: Run the Financial Analyst ***
        # We pass the results to the analyst and save the feedback
        results['analysis'] = get_financial_analysis(results)
        
        return jsonify(results)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)