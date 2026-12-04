# VoiceLamp Whisper FastAPI — Render + Docker

ย้าย API จาก Colab/ngrok มาเป็น Docker Web Service บน Render โดยคงรูปแบบ API ให้ ESP32-S3 ใช้ต่อได้

## Endpoints
- `GET /` — สถานะบริการ
- `GET /health` — health check
- `POST /transcribe` — รับ WAV แบบ multipart/form-data

ส่ง Header `x-api-key: <API_TOKEN>` และ Form field ชื่อ `file`
ชนิดไฟล์ที่รับ: `audio/wav`, `audio/x-wav`, `application/octet-stream`
ขนาดสูงสุดเริ่มต้น 2 MB

## Deploy
1. แตก ZIP แล้ว push ไฟล์ทั้งหมดเข้า GitHub repository
2. Render Dashboard → New → Blueprint แล้วเลือก repository นี้
3. ตรวจ Environment Variables: `API_TOKEN`, `MODEL_SIZE`, `LANGUAGE`
4. รอให้ service เริ่มและดาวน์โหลดโมเดล
5. ทดสอบ `https://<service>.onrender.com/health`
6. ใช้ URL `/transcribe` และ API_TOKEN เดิมใน ESP32 firmware

Render กำหนด `PORT` ให้อัตโนมัติ และ Dockerfile ใช้ค่านั้นแล้ว

## ทดสอบ
```bash
curl -X POST "https://<service>.onrender.com/transcribe" \
  -H "x-api-key: <API_TOKEN>" \
  -F "file=@voice.wav;type=audio/wav"
```

## หมายเหตุ
- ใช้ Faster-Whisper บน CPU ด้วย `int8`; Render ทั่วไปไม่ได้ให้ CUDA GPU
- `small` ใช้ RAM มากกว่า `base`; หาก RAM ไม่พอให้ตั้ง `MODEL_SIZE=base`
- CPU ช้ากว่า Colab T4 GPU
- โมเดลดาวน์โหลดตอนเริ่ม service และอาจดาวน์โหลดใหม่เมื่อ instance ถูกสร้างใหม่
- Render Free อาจ sleep และ RAM อาจไม่พอสำหรับ `small`; เลือก instance ที่มี RAM เพียงพอ
- อย่า commit API_TOKEN หรือไฟล์ `.env` ลง GitHub
