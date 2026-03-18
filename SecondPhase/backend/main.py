from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import httpx
import logging

app = FastAPI()

# Allow cross-origin requests from our React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Web Services URLs
HW1_API_URL = "http://localhost:8080"
EXCHANGE_RATE_API = "https://api.exchangerate-api.com/v4/latest/USD"
DOG_API = "https://dog.ceo/api/breeds/image/random"

@app.get("/")
def root():
    return {"message": "Pet Store Backend API is running."}

# ─── Dashboard (aggregated data from all 3 services) ───

@app.get("/api/dashboard")
async def get_dashboard():
    async with httpx.AsyncClient() as client:
        # Service 1: HW1 API – get all items
        try:
            items_resp = await client.get(f"{HW1_API_URL}/items", timeout=5.0)
            items_resp.raise_for_status()
            items = items_resp.json()
        except httpx.RequestError as e:
            logger.error(f"HW1 API unreachable: {e}")
            raise HTTPException(status_code=503, detail="HW1 API is unavailable. Make sure server.py is running on port 8080.")
        except httpx.HTTPStatusError as e:
            logger.error(f"HW1 API error: {e.response.status_code}")
            raise HTTPException(status_code=e.response.status_code, detail="Error from HW1 API")

        # Service 2: Exchange Rate API
        try:
            rates_resp = await client.get(EXCHANGE_RATE_API, timeout=5.0)
            rates_resp.raise_for_status()
            rates_data = rates_resp.json()
            eur_rate = rates_data.get("rates", {}).get("EUR", 0.92)
        except Exception as e:
            logger.error(f"Exchange rate API error: {e}")
            eur_rate = 0.92  # fallback

        # Service 3: Dog CEO API – one image per item
        # Breed name mappings for multi-word breeds (Dog CEO API format)
        BREED_MAP = {
            "golden retriever": "retriever/golden",
            "labrador retriever": "retriever/labrador",
            "siberian husky": "husky",
            "german shepherd": "germanshepherd",
        }

        enriched = []
        for item in items:
            try:
                name_lower = item.get("name", "").lower().strip()
                breed_path = BREED_MAP.get(name_lower, name_lower)
                breed_url = f"https://dog.ceo/api/breed/{breed_path}/images/random"
                dog_resp = await client.get(breed_url, timeout=3.0)
                dog_resp.raise_for_status()
                image_url = dog_resp.json().get("message", "")
            except Exception:
                # Breed not found — fall back to random dog
                try:
                    dog_resp = await client.get(DOG_API, timeout=3.0)
                    image_url = dog_resp.json().get("message", "")
                except Exception:
                    image_url = f"https://placedog.net/400/300?id={item.get('id','1')}"

            price_usd = float(item.get("price", 0))
            enriched.append({
                **item,
                "price_eur": round(price_usd * eur_rate, 2),
                "image_url": image_url
            })

        return {"status": "success", "eur_rate": eur_rate, "data": enriched}

# ─── CRUD proxies to HW1 API ───

@app.post("/api/items", status_code=201)
async def create_item(request: Request):
    body = await request.json()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{HW1_API_URL}/items", json=body, timeout=5.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=e.response.json())
        except httpx.RequestError as e:
            logger.error(f"HW1 API unreachable on POST: {e}")
            raise HTTPException(status_code=503, detail="HW1 API unavailable")

@app.delete("/api/items/{item_id}")
async def delete_item(item_id: str):
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.delete(f"{HW1_API_URL}/items/{item_id}", timeout=5.0)
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Item not found")
            resp.raise_for_status()
            return {"status": "deleted", "id": item_id}
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail="Error deleting item")
        except httpx.RequestError as e:
            logger.error(f"HW1 API unreachable on DELETE: {e}")
            raise HTTPException(status_code=503, detail="HW1 API unavailable")
