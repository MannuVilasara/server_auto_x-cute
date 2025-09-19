import requests

def main():
    print("Starting Verification Client...")
    print("Enter the otp for verification:")
    otp = input().strip()
    res = requests.post("http://localhost:4000/verify/otp", json={"otp": otp})
    print(res.text)
