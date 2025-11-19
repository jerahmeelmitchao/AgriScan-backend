
import psycopg2
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import base64
import time

app = FastAPI()

# Supabase connection
conn = psycopg2.connect(
    host="khdfpiaircrjwjyyrcbn.supabase.co",
    database="postgres",
    user="postgres",
    password="YOUR_DB_PASSWORD",  # copy from Supabase
    port=5432
)

cursor = conn.cursor()

# API keys from Supabase (or you can hardcode for now)
ORANGE_PI_KEY = "3f9d8b2e-1a6c-4e9a-85f2-7b2c1d9f5a7b"
FRONTEND_KEY = "9c2e1f8a-5b3d-4f7e-8a6c-2d1f9b4e7c3a"

# Pydantic model for upload
class UploadModel(BaseModel):
    api_key: str
    image: str
    gps: dict
    timestamp: int

@app.post("/upload")
def upload(payload: UploadModel):
    # Validate API key
    if payload.api_key != ORANGE_PI_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Decode image (optional: store to file or cloud storage)
    img_bytes = base64.b64decode(payload.image)
    filename = f"{int(time.time())}.jpg"
    with open(filename, "wb") as f:
        f.write(img_bytes)

    # Insert into Supabase database
    cursor.execute("""
        INSERT INTO detections (lat, lng, disease, confidence, image_url, timestamp)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (payload.gps["lat"], payload.gps["lng"], "unknown", 0.0, filename, payload.timestamp))
    conn.commit()

    return {"status": "ok"}

@app.get("/results")
def results(api_key: str):
    if api_key != FRONTEND_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    cursor.execute("SELECT * FROM detections ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    data = [
        {"id": r[0], "lat": r[1], "lng": r[2], "disease": r[3], "confidence": r[4], "image_url": r[5], "timestamp": r[6]}
        for r in rows
    ]
    return {"data": data}
