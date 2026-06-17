# EE Load Calculator — วิธีติดตั้งและรันบนเครื่องอื่น

โปรแกรมนี้เป็น **Streamlit web app** ใช้แค่ Python + 3 ไลบรารี (streamlit, pandas, plotly)
ไม่ต้องใช้อินเทอร์เน็ต (รันในเครื่อง) และไม่ต้องมี vault/wiki — ใช้แค่โฟลเดอร์นี้

## ไฟล์ที่ต้องมี (ครบในโฟลเดอร์นี้แล้ว)
```
app.py  calculations.py  panel_layout.py
price_data.py  standards_data.py  wireway_data.py
requirements.txt   .streamlit/config.toml
```

---

## วิธีรัน (ทำครั้งเดียวตอนติดตั้ง)

### 1. ติดตั้ง Python 3.10+ 
- Windows/Mac: โหลดจาก https://www.python.org/downloads/  
  (ตอนติดตั้งบน Windows ให้ติ๊ก **"Add Python to PATH"**)

### 2. เปิด Terminal / Command Prompt แล้ว cd เข้าโฟลเดอร์นี้
```bash
cd path/to/ee-calculator
```

### 3. (แนะนำ) สร้าง virtual environment แยก
```bash
# Mac / Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 4. ติดตั้งไลบรารี
```bash
pip install -r requirements.txt
```

### 5. รันโปรแกรม
```bash
streamlit run app.py --server.fileWatcherType none
```
เบราว์เซอร์จะเปิดที่ http://localhost:8501 อัตโนมัติ

---

## ครั้งต่อไป (รันซ้ำ) — ทำแค่ 2 ขั้น
```bash
cd path/to/ee-calculator
# เปิด venv (ถ้าใช้): source venv/bin/activate  หรือ  venv\Scripts\activate
streamlit run app.py --server.fileWatcherType none
```

## ปิดโปรแกรม
กด `Ctrl + C` ใน Terminal

## ถ้าช้า / โหลดไม่ขึ้น
มักเกิดจากมี process ค้างหลายตัว — ปิดให้หมดก่อนแล้วรันใหม่ตัวเดียว:
```bash
# Mac/Linux
pkill -9 -f "streamlit run app.py"
# Windows (PowerShell)
taskkill /F /IM streamlit.exe
```

## อยากให้คนอื่นในวง LAN เดียวกันเปิดได้ด้วย
```bash
streamlit run app.py --server.address 0.0.0.0 --server.fileWatcherType none
```
แล้วให้เพื่อนเปิด `http://<IP-เครื่องคุณ>:8501`
