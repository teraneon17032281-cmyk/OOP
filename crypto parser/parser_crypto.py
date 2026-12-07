import requests
from bs4 import BeautifulSoup as BS

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'
}

#название и ссылки на нужные монеты
COINS = [
    ['Bitcoin', 'BTC', 'https://coinmarketcap.com/currencies/bitcoin/'],
    ['Gram', 'GRAM', 'https://coinmarketcap.com/currencies/gram/'],
    ['Tether', 'USDT', 'https://coinmarketcap.com/currencies/tether/'],
    ['Solana', 'SOL', 'https://coinmarketcap.com/currencies/solana/'],
    ['Ethereum', 'ETH', 'https://coinmarketcap.com/currencies/ethereum/'],
]


def get_html(url):
    return requests.get(url, headers=HEADERS, timeout=10)


def get_data(html):
    bs = BS(html, features='html.parser')
    #цена и объем 
    text = bs.find('meta', attrs={'name': 'description'})['content']
    price = text.split('price today is ')[1].split(' ')[0]
    volume = text.split('trading volume of ')[1].split(' ')[0]
    return price, volume.split('.')[0]


def parsing_crypto():
    print('Name | Symbol | Price | Volume 24h')
    for name, symbol, url in COINS:
        response = get_html(url)
        if response.status_code == 200:
            price, volume = get_data(response.text)
            print(name + ' | ' + symbol + ' | ' + price + ' | ' + volume)
        else:
            print(name, 'ошибка, код', response.status_code)


if __name__ == '__main__':
    try:
        parsing_crypto()
    except Exception as error:
        print('Ошибка:', error)
