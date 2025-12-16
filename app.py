from flask import Flask, request, jsonify, render_template_string
import requests
import os

app = Flask(__name__)

# Get keys from environment variables
SITE_KEY = os.environ.get('RECAPTCHA_SITE_KEY', 'YOUR_SITE_KEY_HERE')
SECRET_KEY = os.environ.get('RECAPTCHA_SECRET_KEY', 'YOUR_SECRET_KEY_HERE')

# HTML template for the test page
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>reCAPTCHA v3 Score Tester</title>
    <script src="https://www.google.com/recaptcha/api.js?render={{ site_key }}"></script>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 { color: #333; }
        .btn {
            background: #4285f4;
            color: white;
            padding: 15px 30px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin: 10px 5px;
        }
        .btn:hover { background: #3367d6; }
        .result {
            margin-top: 20px;
            padding: 20px;
            background: #f0f0f0;
            border-radius: 5px;
            display: none;
        }
        .score {
            font-size: 48px;
            font-weight: bold;
            text-align: center;
            margin: 20px 0;
        }
        .score.excellent { color: #0f9d58; }
        .score.good { color: #4285f4; }
        .score.medium { color: #f4b400; }
        .score.low { color: #db4437; }
        .details {
            background: #333;
            color: #0f0;
            padding: 15px;
            border-radius: 5px;
            font-family: monospace;
            white-space: pre-wrap;
            font-size: 12px;
        }
        .info {
            background: #e8f5e9;
            padding: 15px;
            border-radius: 5px;
            margin: 15px 0;
        }
        .actions { margin: 20px 0; }
        select {
            padding: 10px;
            font-size: 14px;
            margin: 10px 5px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>reCAPTCHA v3 Score Tester</h1>
        
        <div class="info">
            <strong>Site Key:</strong> {{ site_key[:20] }}...<br>
            <strong>Domain:</strong> <span id="domain"></span>
        </div>
        
        <div class="actions">
            <label>Action: </label>
            <select id="action">
                <option value="submit">submit</option>
                <option value="login">login</option>
                <option value="homepage">homepage</option>
                <option value="test">test</option>
            </select>
            
            <button class="btn" onclick="testScore()">Test Score</button>
        </div>
        
        <div class="result" id="result">
            <h2>Result</h2>
            <div class="score" id="scoreDisplay">-</div>
            <div id="scoreLabel"></div>
            <h3>Full Response:</h3>
            <div class="details" id="details"></div>
        </div>
        
        <h3>API Endpoint</h3>
        <p>Your solver can verify tokens using:</p>
        <code>POST /api/test-solver</code>
        <pre>{ "token": "your-recaptcha-token" }</pre>
    </div>
    
    <script>
        document.getElementById('domain').textContent = window.location.hostname;
        
        async function testScore() {
            const action = document.getElementById('action').value;
            const resultDiv = document.getElementById('result');
            const scoreDisplay = document.getElementById('scoreDisplay');
            const scoreLabel = document.getElementById('scoreLabel');
            const details = document.getElementById('details');
            
            resultDiv.style.display = 'block';
            scoreDisplay.textContent = '...';
            scoreDisplay.className = 'score';
            scoreLabel.textContent = 'Generating token...';
            details.textContent = '';
            
            try {
                const token = await grecaptcha.execute('{{ site_key }}', { action: action });
                scoreLabel.textContent = 'Verifying token...';
                
                const response = await fetch('/api/verify', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ token: token, action: action })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    const score = data.score;
                    scoreDisplay.textContent = score.toFixed(2);
                    
                    if (score >= 0.9) {
                        scoreDisplay.className = 'score excellent';
                        scoreLabel.innerHTML = 'EXCELLENT - Very likely human';
                    } else if (score >= 0.7) {
                        scoreDisplay.className = 'score good';
                        scoreLabel.innerHTML = 'GOOD - Likely human';
                    } else if (score >= 0.5) {
                        scoreDisplay.className = 'score medium';
                        scoreLabel.innerHTML = 'MEDIUM - Suspicious';
                    } else {
                        scoreDisplay.className = 'score low';
                        scoreLabel.innerHTML = 'LOW - Likely bot';
                    }
                } else {
                    scoreDisplay.textContent = 'X';
                    scoreLabel.textContent = 'Verification failed: ' + (data.error || JSON.stringify(data['error-codes']));
                }
                
                details.textContent = JSON.stringify(data, null, 2);
                
            } catch (error) {
                scoreDisplay.textContent = 'X';
                scoreLabel.textContent = 'Error: ' + error.message;
                details.textContent = error.toString();
            }
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, site_key=SITE_KEY)

@app.route('/api/verify', methods=['POST'])
def verify_api():
    data = request.get_json() or {}
    token = data.get('token', '')
    action = data.get('action', '')
    
    if not token:
        return jsonify({'success': False, 'error': 'No token provided'}), 400
    
    try:
        response = requests.post('https://www.google.com/recaptcha/api/siteverify', data={
            'secret': SECRET_KEY,
            'response': token,
            'remoteip': request.remote_addr
        }, timeout=10)
        
        result = response.json()
        result['verified_action'] = action
        result['token_length'] = len(token)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/test-solver', methods=['POST'])
def test_solver():
    """Endpoint for your solver to test tokens and get scores"""
    data = request.get_json() or {}
    token = data.get('token', '')
    
    if not token:
        return jsonify({'success': False, 'error': 'No token provided'}), 400
    
    try:
        response = requests.post('https://www.google.com/recaptcha/api/siteverify', data={
            'secret': SECRET_KEY,
            'response': token
        }, timeout=10)
        
        result = response.json()
        
        return jsonify({
            'success': result.get('success', False),
            'score': result.get('score'),
            'action': result.get('action'),
            'hostname': result.get('hostname'),
            'challenge_ts': result.get('challenge_ts'),
            'error_codes': result.get('error-codes', [])
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'site_key_set': SITE_KEY != 'YOUR_SITE_KEY_HERE'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
