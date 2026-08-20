import requests
import datetime
import time
import schedule

# --- CONFIGURATION ---
APP_ID = "eed60386-c9f2-4a00-8b3f-7524f158b0d4"
REST_API_KEY = "os_v2_app_53lahbwj6jfabcz7ouspcwfq2stamilmuacexfnsp6bnlm7kamsz5egzbqzympkfdzn5iy3vwcgipreuyj3c3ypkadm7bq5our7xany"

# OneSignal API endpoint
URL = "https://onesignal.com/api/v1/notifications"
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Basic {REST_API_KEY}"
}

def schedule_daily_notifications():
    print(f"[{datetime.datetime.now()}] Waking up to schedule today's notifications...")
    
    # We use a try-except block so that if your server loses internet,
    # the script won't crash and will survive to run again tomorrow.
    try:
        today_str = datetime.date.today().strftime("%Y-%m-%d")

        notifications = [
            {"letter": "M", "template_id": "d17a63b6-7218-404b-9e13-c6787c94cf8b", "time_of_day": "9:15 AM"},
            {"letter": "D", "template_id": "d04272b0-9056-4686-b6c5-9191525443cb", "time_of_day": "12:30 PM"},
            {"letter": "E", "template_id": "0c6d0b1f-16b3-463b-a9be-148a46678837", "time_of_day": "8:15 PM"}
        ]

        for notif in notifications:
            formatted_name = f"{today_str} / {notif['letter']}"

            payload = {
                "app_id": APP_ID,
                "included_segments": ["Subscribed Users"],
                "template_id": notif["template_id"],
                "name": formatted_name,
                "delayed_option": "timezone",
                "delivery_time_of_day": notif["time_of_day"]
            }

            response = requests.post(URL, json=payload, headers=HEADERS)

            if response.status_code == 200:
                print(f"  ✅ Scheduled: {formatted_name} for {notif['time_of_day']} (User Timezone)")
            else:
                print(f"  ❌ Failed to schedule {formatted_name}. Error: {response.text}")
                
    except Exception as e:
        print(f"  ⚠️ Critical Error during scheduling: {e}")

# --- SCHEDULING LOGIC ---

# Set the script to run the function every day at 12:01 AM (Server time)
# You can change "00:01" to whatever time "beginning of the day" means for your server.
schedule.every().day.at("00:01").do(schedule_daily_notifications)

print("Starting OneSignal Automation Script...")
print("The script is now alive and waiting for 00:01 AM.")

# --- THE INFINITE LOOP ---
# This loop keeps the script running forever.
while True:
    # Checks if there are any scheduled tasks pending at this exact minute
    schedule.run_pending()
    
    # Put the script to sleep for 60 seconds before checking again.
    # This prevents the script from maxing out your CPU!
    time.sleep(60)
