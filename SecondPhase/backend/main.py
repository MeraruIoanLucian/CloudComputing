from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
import logging

app = FastAPI()

# Allow cross-origin requests from our upcoming React frontend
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
    return {"message": "Backend Aggregator API is running. Go to /api/dashboard"}

@app.get("/api/dashboard")
async def get_dashboard():
    async with httpx.AsyncClient() as client:
        # Request 1: HW1 API (Items)
        try:
            items_response = await client.get(f"{HW1_API_URL}/items", timeout=5.0)
            items_response.raise_for_status()
            items = items_response.json()
        except httpx.RequestError as e:
            logger.error(f"Error fetching from HW1 API: {e}")
            raise HTTPException(status_code=503, detail="HW1 API is unavailable. Please ensure server.py is running on port 8080.")
        except httpx.HTTPStatusError as e:
            logger.error(f"HW1 API returned error status: {e.response.status_code}")
            raise HTTPException(status_code=e.response.status_code, detail="Error fetching from HW1 API")

        # Request 2: Exchange Rates
        try:
            rates_response = await client.get(EXCHANGE_RATE_API, timeout=5.0)
            rates_response.raise_for_status()
            rates_data = rates_response.json()
            eur_rate = rates_data.get("rates", {}).get("EUR", 0.92)
        except Exception as e:
            logger.error(f"Error fetching exchange rates: {e}")
            eur_rate = 0.92  # Default fallback if API fails so UI still functions

        # Request 3: Random Images for items
        enriched_items = []
        for item in items:
            try:
                # Fetch a random dog image for each item to act as the "product image"
                dog_response = await client.get(DOG_API, timeout=3.0)
                dog_response.raise_for_status()
                image_url = dog_response.json().get("message", "https://picsum.photos/400")
            except Exception as e:
                logger.error(f"Error fetching dog image: {e}")
                image_url = f"https://picsum.photos/seed/{item.get('id', '1')}/400/300"
            
            # Enrich item
            price_usd = float(item.get("price", 0))
            enriched_items.append({
                **item,
                "price_eur": round(price_usd * eur_rate, 2),
                "image_url": image_url
            })

        return {
            "status": "success",
            "currency_rate_used": {"EUR": eur_rate},
            "data": enriched_items
        }
