#include <WiFi.h>
#include <HTTPClient.h>
#include "DHT.h"

#define DHTTYPE DHT22
#define DHTPIN 4
DHT dht(DHTPIN, DHTTYPE);

// ADC Pins (ESP32)
#define LDR_PIN 34
#define DUST_PIN 35
#define VOLTAGE_PIN 32
#define CURRENT_PIN 33

// Constants
const float EXPECTED_POWER = 235.0;

// ===== WIFI =====
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// ===== DJANGO API =====
const char* serverURL = "http://192.168.56.1:8000/api/data/";  
// ↑ Replace with your Django IP

void setup() {
  Serial.begin(115200);
  dht.begin();

  // WiFi connect
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected!");
}

void loop() {

  // ===== LUX =====
  int ldrRaw = analogRead(LDR_PIN);
  int lux = map(ldrRaw, 0, 4095, 0, 100000);

  // ===== DUST =====
  int dustRaw = analogRead(DUST_PIN);
  float dust_index = map(dustRaw, 0, 4095, 0, 100);

  // ===== VOLTAGE & CURRENT =====
  int voltRaw = analogRead(VOLTAGE_PIN);
  int currRaw = analogRead(CURRENT_PIN);

  float voltage = map(voltRaw, 0, 4095, 0, 24);
  float current = map(currRaw, 0, 4095, 0, 10);

  float lightFactor = lux / 100000.0;
  voltage *= lightFactor;
  current *= lightFactor;

  // ===== POWER =====
  float actual_power = voltage * current;

  // ===== EFFICIENCY =====
  float efficiency = (actual_power / EXPECTED_POWER) * 100.0;
  efficiency -= dust_index * 0.5;
  if (efficiency < 0) efficiency = 0;

  // ===== TEMPERATURE =====
  float temperature = dht.readTemperature();
  if (isnan(temperature)) temperature = 0;

  // ===== TIME OF DAY =====
  String time_of_day;
  if (lux < 5000) time_of_day = "Night";
  else if (lux < 20000) time_of_day = "Morning";
  else if (lux < 60000) time_of_day = "Afternoon";
  else time_of_day = "Noon";

  // ===== SEND TO DJANGO =====
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverURL);
    http.addHeader("Content-Type", "application/json");

    String json = "{";
    json += "\"lux\":" + String(lux) + ",";
    json += "\"dust_index\":" + String(dust_index, 2) + ",";
    json += "\"voltage\":" + String(voltage, 2) + ",";
    json += "\"current\":" + String(current, 2) + ",";
    json += "\"actual_power\":" + String(actual_power, 2) + ",";
    json += "\"efficiency\":" + String(efficiency, 2) + ",";
    json += "\"temperature\":" + String(temperature, 2) + ",";
    json += "\"time_of_day\":\"" + time_of_day + "\"";
    json += "}";

    int code = http.POST(json);

    Serial.print("HTTP Code: ");
    Serial.println(code);
    Serial.println(json);

    http.end();
  } else {
    Serial.println("WiFi Disconnected");
  }

  delay(2000);
}
