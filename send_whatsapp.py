import time
import pandas as pd
import google.generativeai as genai
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from config import *

# ─────────────────────────────────────────
#   STEP 1: Generate Message with Gemini AI
# ─────────────────────────────────────────
def generate_message(name, company=""):
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")

        prompt = f"""
        {MESSAGE_BRIEF}

        Recipient Name: {name}
        Recipient Company: {company if company else "not specified"}
        Sender Name: {SENDER_NAME}

        Rules:
        - Start with Hi {name},
        - Write ONLY the message body
        - Keep it under 100 words
        - WhatsApp friendly tone
        - End with: Regards, {SENDER_NAME}
        """

        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        print(f"   ⚠ AI failed, using default message. Error: {e}")
        return f"""Hi {name},

I hope you're doing well! 

My name is {SENDER_NAME}. We are currently hiring talented professionals to join our growing team.

If you're interested in exploring this opportunity, please reply to this message and I'll share more details.

Looking forward to hearing from you!

Regards,
{SENDER_NAME}"""


# ─────────────────────────────────────────
#   STEP 2: Send WhatsApp Message
# ─────────────────────────────────────────
def send_whatsapp(driver, phone, message):
    try:
        # Open WhatsApp Web with phone number
        url = f"https://web.whatsapp.com/send?phone={phone}&text={message}"
        driver.get(url)

        # Wait for message box to load
        wait = WebDriverWait(driver, 30)
        msg_box = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')
            )
        )

        time.sleep(3)

        # Send message
        msg_box.send_keys(Keys.ENTER)
        time.sleep(2)

        return True

    except Exception as e:
        print(f"   ✗ Failed to send to {phone}: {e}")
        return False


# ─────────────────────────────────────────
#   STEP 3: Read Excel & Send to All
# ─────────────────────────────────────────
def main():
    print("\n" + "="*50)
    print("   AI WHATSAPP SENDER — by Harshali Sanap")
    print("="*50)

    # Read Excel file
    try:
        df = pd.read_excel(EXCEL_FILE)
        df.columns = df.columns.str.lower().str.strip()
        print(f"\n✅ Excel loaded: {len(df)} contacts found\n")
    except Exception as e:
        print(f"\n❌ Error reading Excel file: {e}")
        print("Make sure 'contacts.xlsx' is in the same folder!")
        return

    # Check phone column exists
    if "phone" not in df.columns:
        print("❌ No 'phone' column found in Excel!")
        print("Make sure your Excel has a column named 'phone'")
        return

    # Filter valid contacts
    df = df[df["phone"].notna()]
    df["phone"] = df["phone"].astype(str).str.strip()
    print(f"📱 Valid contacts: {len(df)}\n")

    # Open Chrome with WhatsApp Web
    print("🌐 Opening WhatsApp Web in Chrome...")
    print("⚠️  SCAN QR CODE with your phone to login!\n")

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_experimental_option("detach", True)

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    driver.get("https://web.whatsapp.com")

    print("👉 Scan the QR code in Chrome browser!")
    print("👉 After scanning, press ENTER here to continue...")
    input()

    sent = 0
    failed = 0

    for index, row in df.iterrows():
        phone   = str(row["phone"]).strip()
        name    = str(row.get("name", "there")).strip() if "name" in df.columns else "there"
        company = str(row.get("company", "")).strip() if "company" in df.columns else ""

        print(f"\n📨 Sending to: {phone} ({name})")

        # Generate AI message
        print("   🤖 Generating message with AI...")
        message = generate_message(name, company)

        # Send WhatsApp message
        print("   📤 Sending...")
        success = send_whatsapp(driver, phone, message)

        if success:
            sent += 1
            print(f"   ✅ Sent successfully!")
        else:
            failed += 1

        # Delay to avoid ban
        if index < len(df) - 1:
            print(f"   ⏳ Waiting {DELAY_BETWEEN_MESSAGES} seconds...")
            time.sleep(DELAY_BETWEEN_MESSAGES)

    # Final report
    print("\n" + "="*50)
    print(f"   ✅ DONE! Sent: {sent}  ❌ Failed: {failed}  📱 Total: {len(df)}")
    print("="*50 + "\n")

    driver.quit()


if __name__ == "__main__":
    main()