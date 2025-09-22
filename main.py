import requests
import time
from bs4 import BeautifulSoup
from bs4.element import Tag, ResultSet
from pydantic import BaseModel


SEARCH_BASE_URL: str = "https://biggo.com.tw/s/"


class Item(BaseModel):
    title: str
    link: str
    price_str: str
    price: int


def crawl_single_page(keywords: str, page: int) -> tuple[list[Item], bool]:
    items: list[Item] = []
    full_url: str = f"{SEARCH_BASE_URL}{keywords}"
    full_url += f"?p={page}" if page > 1 else ""
    response: requests.Response = requests.get(full_url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
    })

    soup: BeautifulSoup = BeautifulSoup(response.text, "html.parser")
    has_no_more: bool = soup.find(
        "div", class_="ProductSearchResult_no-more-lable__hkjYT") is not None
    item_elements: ResultSet = soup.find_all(
        "div", class_="ProductItemListPC_product-item-list-PC__zP1Sg")

    for item in item_elements:
        title_element: Tag = item.find(
            "div", class_="ProductItemListPC_product-title__XZPbn")
        price_str: str = item.find(
            "div", class_="ProductItemListPC_product-price__ETFme").text
        price_str = price_str.replace("\n", "").replace(
            " ", "").replace("$", "").replace(",", "")
        price: int = 0

        # 如果是區間價格，取中間值的整數
        if price_str.__contains__("~"):
            price_1: int = int(price_str.split("~")[0])
            price_2: int = int(price_str.split("~")[1])
            price = (price_1 + price_2) // 2
        else:
            price = int(price_str) if price_str.isdigit() else 0

        items.append(Item(
            title=title_element.find("a").text,
            link=title_element.find("a")["href"],
            price_str=price_str,
            price=price,
        ))

    return items, has_no_more


def crawl_multiple_pages(keywords: str, pages: int) -> list[Item]:
    all_items: list[Item] = []
    has_no_more: bool = False
    if pages == -1:
        while not has_no_more:
            items, has_no_more = crawl_single_page(
                keywords, len(all_items) // 30 + 1)
            all_items.extend(items)
            time.sleep(1)  # Be polite and avoid overwhelming the server
    else:
        for page in range(1, pages + 1):
            items, has_no_more = crawl_single_page(keywords, page)
            all_items.extend(items)
            if has_no_more:
                break
            time.sleep(1)  # Be polite and avoid overwhelming the server
    return all_items


def main() -> None:
    keywords: str = "laptop"
    pages_to_crawl: int = 10
    items = crawl_multiple_pages(keywords, pages_to_crawl)

    for item in sorted(items, key=lambda x: x.price):
        print(f"{item.title} {item.price}")


if __name__ == "__main__":
    main()
