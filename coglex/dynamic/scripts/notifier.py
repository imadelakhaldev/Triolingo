import requests
import datetime
import time
import schedule

# Your exact App ID and API Key
ONESIGNAL_APP_ID = "eed60386-c9f2-4a00-8b3f-7524f158b0d4"
ONESIGNAL_API_KEY = "os_v2_app_53lahbwj6jfabcz7ouspcwfq2stamilmuacexfnsp6bnlm7kamsz5egzbqzympkfdzn5iy3vwcgipreuyj3c3ypkadm7bq5our7xany"

# The endpoint used in your example
URL = "https://api.onesignal.com/notifications"

HEADERS = {
    # CRUCIAL FIX: Using 'Key' instead of 'Basic' for v2 tokens
    "Authorization": f"Key {ONESIGNAL_API_KEY}",
    "Content-Type": "application/json",
}

def schedule_daily_notifications():
    print(f"[{datetime.datetime.now()}] Waking up to schedule today's notifications...")

    try:
        today_str = datetime.date.today().strftime("%Y-%m-%d")

        # Time formatting changed to match documentation exact requirements (e.g. 9:15AM)
        notifications = [
            {"letter": "M", "template_id": "d17a63b6-7218-404b-9e13-c6787c94cf8b", "time_of_day": "9:15AM"},
            {"letter": "D", "template_id": "d04272b0-9056-4686-b6c5-9191525443cb", "time_of_day": "12:30PM"},
            {"letter": "E", "template_id": "0c6d0b1f-16b3-463b-a9be-148a46678837", "time_of_day": "8:15PM"}  # 20:15 = 8:15 PM
        ]

        for notif in notifications:
            formatted_name = f"{today_str} / {notif['letter']}"

            payload = {
                "app_id": ONESIGNAL_APP_ID,
                "included_segments": ["Total Subscriptions"],
                "template_id": notif["template_id"],

                # Internal name for your dashboard tracking
                "name": formatted_name,

                # Per-user timezone delivery
                "delayed_option": "timezone",
                "delivery_time_of_day": notif["time_of_day"],
            }

            resp = requests.post(URL, headers=HEADERS, json=payload)

            if resp.status_code == 200:
                data = resp.json()
                if data.get("id") and data.get("recipients", 0) > 0:
                    print(f"  ✅ SUCCESS: Scheduled {formatted_name} for {notif['time_of_day']} | Recipients: {data['recipients']} | ID: {data['id']}")
                else:
                    print(f"  ⚠️ Warning: API accepted it, but still found 0 recipients for {formatted_name}. Response: {data}")
            else:
                print(f"  ❌ Failed. Status: {resp.status_code}, Response: {resp.text}")

    except Exception as e:
        print(f"  ⚠️ Critical Error during execution: {e}")


# --- SCHEDULING LOGIC ---

# Run the function every day at 1 minute past midnight
schedule.every().day.at("00:01").do(schedule_daily_notifications)

# UNCOMMENT THE LINE BELOW to test it immediately right now when you run the script!
# schedule_daily_notifications()

print("Starting OneSignal Automation Script...")
print("Waiting for 00:01 AM...")

while True:
    schedule.run_pending()
    time.sleep(60)
