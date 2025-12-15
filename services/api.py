import aiohttp
from config import API_URL
from aiohttp import ClientConnectorError

async def post(url, data, token=None):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as resp:
                return resp.status, await resp.json()
    except ClientConnectorError:
        return None, {"error": "Server ishlamayapti"}
    except Exception as e:
        return None, {"error": f"Xatolik: {str(e)}"}


async def get(url, token=None):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
    }
    
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                return resp.status, await resp.json()
    except ClientConnectorError:
        return None, {"error": "Server ishlamayapti"}
    except Exception as e:
        return None, {"error": f"xatolik: {str(e)}"}