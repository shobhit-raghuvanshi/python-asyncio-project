import asyncio
import aiohttp
import json

semaphore = asyncio.Semaphore(5)

async def fetch(session, url):
    async with semaphore:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json()


async def main():
    urls = [
        # JSONPlaceholder
        "https://jsonplaceholder.typicode.com/users",
        "https://jsonplaceholder.typicode.com/posts",
        "https://jsonplaceholder.typicode.com/comments",
        "https://jsonplaceholder.typicode.com/albums",
        "https://jsonplaceholder.typicode.com/photos",
        "https://jsonplaceholder.typicode.com/todos",
        "https://jsonplaceholder.typicode.com/users/1",
        "https://jsonplaceholder.typicode.com/posts/1",
        "https://jsonplaceholder.typicode.com/comments/1",
        "https://jsonplaceholder.typicode.com/todos/1",

        # DummyJSON
        "https://dummyjson.com/users",
        "https://dummyjson.com/posts",
        "https://dummyjson.com/comments",
        "https://dummyjson.com/todos",
        "https://dummyjson.com/products",
        "https://dummyjson.com/carts",
        "https://dummyjson.com/recipes",
        "https://dummyjson.com/quotes",
        "https://dummyjson.com/users/1",
        "https://dummyjson.com/products/1",
    ]

    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        results = await asyncio.gather(*(fetch(session,url) for url in urls), return_exceptions=True)
        
    combined_data = {}

    for url, result in zip(urls, results):
        key = url.rstrip("/").split("/")[-1]

        if isinstance(result, Exception):
            combined_data[url] = {"error": str(result)}
        else:
            combined_data[url] = result

    # Combined JSON output
    print(json.dumps(combined_data, indent=4))

    # Save to file
    with open("combined.json", "w") as file:
        json.dump(combined_data, file, indent=4)

asyncio.run(main())