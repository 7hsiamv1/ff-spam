from flask import Flask, request, jsonify
import requests
import json
import threading
import os
from byte import Encrypt_ID, encrypt_api

app = Flask(__name__)

# টোকেন লোড করার ফাংশনটি আপনার কোডে মিসিং ছিল
def load_tokens(server):
    filename = f"tokens_{server.lower()}.json"
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                # JSON ফাইল থেকে শুধুমাত্র jwt_token গুলো বের করে লিস্ট আকারে রিটার্ন করবে
                return [item.get("jwt_token") for item in data if "jwt_token" in item]
        except Exception as e:
            print(f"Error reading file: {e}")
            return []
    return []

def send_friend_request(uid, token, results):
    try:
        encrypted_id = Encrypt_ID(uid)
        if not encrypted_id:
             results["failed"] += 1
             return

        payload = f"08a7c4839f1e10{encrypted_id}1801"
        encrypted_payload = encrypt_api(payload)

        # URL টি খালি ছিল, এখানে আপনার সঠিক গেম সার্ভার URL বসাতে হবে।
        # উদাহরণস্বরূপ ফ্রি ফায়ারের একটি কমন এন্ডপয়েন্ট ব্যবহার করা হলো, আপনার সঠিকটি জানা থাকলে পরিবর্তন করুন।
        url = "https://clientbp.ggblueshark.com/Friend/SendRequest" 
        
        headers = {
            "Expect": "100-continue",
            "Authorization": f"Bearer {token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB51",
            "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": str(len(bytes.fromhex(encrypted_payload))),
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; SM-N975F Build/PI)",
            "Host": "clientbp.ggblueshark.com",
            "Connection": "close",
            "Accept-Encoding": "gzip, deflate, br"
        }

        response = requests.post(url, headers=headers, data=bytes.fromhex(encrypted_payload), timeout=5)

        if response.status_code == 200:
            results["success"] += 1
        else:
            results["failed"] += 1
    except Exception as e:
        print(f"Request Error: {e}")
        results["failed"] += 1

@app.route("/", methods=["GET"])
def home():
    return "API is Running!"

@app.route("/send_requests", methods=["GET"])
def send_requests():
    uid = request.args.get("uid")
    server = request.args.get("server", "bd").upper()  # Default to BD

    if not uid:
        return jsonify({"error": "uid parameter is required"}), 400

    # মিসিং ফাংশনটি এখন কাজ করবে
    tokens = load_tokens(server)
    
    if not tokens:
        return jsonify({"error": f"No tokens found for server: {server} or file missing"}), 500

    results = {"success": 0, "failed": 0}
    threads = []

    # থ্রেডিং কমানো হয়েছে যাতে Vercel এ টাইমআউট না খায় (Free Tier এ ১০ সেকেন্ড লিমিট থাকে)
    max_threads = 50 
    
    for token in tokens[:max_threads]:
        thread = threading.Thread(target=send_friend_request, args=(uid, token, results))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    status = 1 if results["success"] != 0 else 2

    return jsonify({
        "credit": "@Adil",
        "success_count": results["success"],
        "failed_count": results["failed"],
        "status": status
    })

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)