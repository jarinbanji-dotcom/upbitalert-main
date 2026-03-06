import time

import aiohttp
import asyncio

import bybit


token_symbol=[""]

EXCHANGES = {
    "Bybit": "https://api.bybit.com/v5/market/instruments-info?category=spot",
    "Bitget": "https://api.bitget.com/api/v2/spot/public/symbols",
    "Binance": "https://api.binance.com/api/v3/exchangeInfo",
    "Coinbase Exchange": "https://api.exchange.coinbase.com/products",
    "KuCoin": "https://api.kucoin.com/api/v2/symbols",
    "OKX": "https://www.okx.com/api/v5/public/instruments?instType=SPOT",
}

async def fetch_symbols(session, exchange, url):
    async with session.get(url, timeout=10) as resp:
        data = await resp.json()

      
            





        if exchange == "Bybit":

            return exchange, {
                s["baseCoin"]
                for s in data["result"]["list"]
                if s["status"] == "Trading"
            }

        if exchange == "Binance":
            return exchange, {
                s["baseAsset"]
                for s in data["symbols"]
                if s["status"] == "TRADING"
            }

        if exchange == "Coinbase Exchange":
            return exchange, {
                p["base_currency"]
                for p in data
                if p["status"] == "online"
            }



        if exchange == "OKX":
            return exchange, {
                s["baseCcy"]
                for s in data["data"]
                if s["state"] == "live"
            }



        if exchange == "Bitget":
            return exchange, {
                s["baseCoin"]
                for s in data["data"]
                if s["status"] == "online"
            }

        if exchange == "KuCoin":
            return exchange, {
                s["baseCurrency"]
                for s in data["data"]
                if s["enableTrading"]
            }

async def check_listing(token_symbol: str,session: aiohttp.ClientSession):
    token_symbol = token_symbol.upper()
    tasks = [fetch_symbols(session, name, url) for name, url in EXCHANGES.items()]

    # gather runs all tasks concurrently
    results = await asyncio.gather(*tasks)

    return {
        exchange
        for exchange, symbols in results
        if token_symbol in symbols
    }



async def main():
    token = token_symbol[0]

    print("hello")
    print("ticker is :", token_symbol[0])

    symbol = f"{token_symbol[0]}USDT"
    print("symbol is :", symbol)



    qty=6

    st=time.time()

    for i in range(3):
        try:
            bybit.place_aggressive_spot_buy(symbol,qty)
            break
        except Exception as e:
            print(f"Attempt {i+1} failed. Error: {e}")
    en=time.time()
    print("total time taken : ",en-st)

    #asyncio.create_task(asyncio.to_thread(bybit.wait_order))

    

    

    # 1. Create ONE session for the entire application lifecycle
    async with aiohttp.ClientSession() as session:
        st = time.time()

        # 2. Pass the session into your logic
        listed_on = await check_listing(token, session)

        en = time.time()
        print(f"{token} is listed on:", listed_on)
        print(f"Total time taken: {en - st:.4f} seconds")

async def test(symbol):
    token_symbol[0]=symbol
    await main()










