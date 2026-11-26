#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define ALERT_PIN 2  // Built-in Blue LED (അല്ലെങ്കിൽ External LED/Buzzer)

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

// --- നിന്റെ Wi-Fi വിവരങ്ങൾ ഇവിടെ കൊടുക്കുക ---
const char* ssid = "WIFI_NAME";
const char* password = "WIFI_PASSWORD";

// നിന്റെ PC-യുടെ IP (192.168.1.35) & Port 5000
const char* serverUrl = "http://192.168.1.35:5000/api/soc-data";

void setup() {
  Serial.begin(115200);
  pinMode(ALERT_PIN, OUTPUT);
  digitalWrite(ALERT_PIN, LOW);

  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED not found!");
    for (;;);
  }

  display.clearDisplay();
  display.setTextColor(WHITE);
  display.setTextSize(1);
  display.setCursor(10, 20);
  display.println("YAZIFORGE SOC LAB");
  display.setCursor(15, 36);
  display.println("Connecting WiFi...");
  display.display();

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  display.clearDisplay();
  display.setCursor(20, 28);
  display.println("WIFI CONNECTED!");
  display.display();
  delay(1000);
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
   http.begin(serverUrl);
http.setTimeout(20000); // 20 seconds timeout
int httpCode = http.GET();

if (httpCode == 200) {
  JsonDocument filter;
  filter["win_fail"] = true;
  filter["win_ok"] = true;
  filter["lin_fail"] = true;
  filter["lin_ok"] = true;
  filter["critical_alert"] = true;
  filter["critical_reason"] = true;

  JsonDocument doc;
  DeserializationError error = deserializeJson(doc, http.getStream(), DeserializationOption::Filter(filter));
      if (!error) {
        bool isCritical = doc["critical_alert"];
        const char* reason = doc["critical_reason"] | "THREAT DETECTED";

        if (isCritical) {
          // CRITICAL ALERT MODE: OLED ബ്ലിങ്ക് + LED/Buzzer ഓൺ
          display.clearDisplay();
          display.setTextSize(1);
          display.setCursor(4, 10);
          display.println("!! CRITICAL ALERT !!");
          display.drawLine(0, 24, 128, 24, WHITE);
          display.setCursor(0, 34);
          display.println(reason);
          display.display();

          for (int i = 0; i < 6; i++) {
            display.invertDisplay(i % 2 == 0);
            digitalWrite(ALERT_PIN, i % 2 == 0 ? HIGH : LOW);
            delay(400);
          }
          display.invertDisplay(false);
          digitalWrite(ALERT_PIN, LOW);
        } else {
          // NORMAL MODE: Live Counts (Win + Linux + Total)
          int winFail = doc["win_fail"];
          int winOk   = doc["win_ok"];
          int linFail = doc["lin_fail"];
          int linOk   = doc["lin_ok"];

          display.invertDisplay(false);
          digitalWrite(ALERT_PIN, LOW);
          display.clearDisplay();

          // Header
          display.setTextSize(1);
          display.setCursor(12, 0);
          display.println("YAZIFORGE SOC LAB");
          display.drawLine(0, 10, 128, 10, WHITE);

          // Windows Stats
          display.setCursor(0, 18);
          display.printf("WIN  OK:%-3d FAIL:%-3d", winOk, winFail);

          // Linux Stats
          display.setCursor(0, 32);
          display.printf("LIN  OK:%-3d FAIL:%-3d", linOk, linFail);

          // Total Summary
          display.drawLine(0, 46, 128, 46, WHITE);
          display.setCursor(0, 52);
          display.printf("TOT  OK:%-3d FAIL:%-3d", (winOk + linOk), (winFail + linFail));

          display.display();
          delay(5000);
        }
      }
    } else {
      // Server-ലേക്ക് കണക്ട് ആവാൻ പറ്റിയില്ലെങ്കിൽ
      display.clearDisplay();
      display.setTextSize(1);
      display.setCursor(12, 20);
      display.println("SOC SERVER OFFLINE");
      display.setCursor(20, 36);
      display.printf("HTTP ERR: %d", httpCode);
      display.display();
      delay(3000);
    }
    http.end();
  } else {
    delay(2000);
  }
}