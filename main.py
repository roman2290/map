import math
import time
import json
from PIL import Image, ImageDraw
import requests
from io import BytesIO

TILE_SIZE = 256
SAMARA_LON, SAMARA_LAT = 50.101801, 53.195533
API_KEY = "API KEY"

def wgs_to_mercator(lon, lat):
    """Преобразование географических координат в проекцию Web Mercator"""
    x = lon * 20037508.34 / 180
    y = math.log(math.tan((90 + lat) * math.pi / 360)) / (math.pi / 180)
    y = y * 20037508.34 / 180
    return x, y

def get_tile_coords(lon, lat, zoom):
    """Получение координат тайла для точки"""
    # Конвертация в проекцию Меркатора
    mx, my = wgs_to_mercator(lon, lat)
    
    # Масштабный коэффициент
    scale = 2 ** zoom
    
    # Нормализация координат
    x = (mx + 20037508.34) / 40075016.68 * scale
    y = (20037508.34 - my) / 40075016.68 * scale
    
    return int(x), int(y)

def get_yandex_tile(tile_x, tile_y, zoom):
    """Загрузка тайла с Яндекс.Карт"""
    # Правильный URL для Яндекс.Карт
    #url = f"https://core-renderer-tiles.maps.yandex.net/tiles?l=map&x={tile_x}&y={tile_y}&z={zoom}"
    url=f"https://tiles.api-maps.yandex.ru/v1/tiles/?x={tile_x}&y={tile_y}&z={zoom}&lang=ru_RU&l=map&apikey={API_KEY}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "image/webp,image/*,*/*;q=0.8",
        "Referer": "https://yandex.ru/maps/"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Проверяем, что ответ - изображение
        if 'image' not in response.headers.get('Content-Type', ''):
            print(f"Сервер вернул не изображение: {response.text[:100]}")
            return None
            
        return Image.open(BytesIO(response.content))
    except Exception as e:
        print(f"Ошибка при загрузке тайла {tile_x},{tile_y}: {str(e)}")
        return None

def draw_map_with_coords(zoom, output_path):
    """Создание карты с координатами"""
    # 1. Определяем центральный тайл
    tile_x, tile_y = get_tile_coords(SAMARA_LON, SAMARA_LAT, zoom)
    # tile_x = tile_x // TILE_SIZE  # Конвертируем пиксели в номер тайла
    # tile_y = tile_y // TILE_SIZE
    
    # 2. Создаем холст (3x3 тайла)
    img = Image.new('RGB', (TILE_SIZE*3, TILE_SIZE*3))
    draw = ImageDraw.Draw(img)
    
    # 3. Добавляем тайлы
    for i in range(3):
        for j in range(3):
            dx, dy = i-1, j-1  # смещение от центра
            
            # Загрузка тайла
            tile = get_yandex_tile(tile_x+dx, tile_y+dy, zoom)
            
            if tile:
                img.paste(tile, (i*TILE_SIZE, j*TILE_SIZE))
                # Подпись тайла
                draw.text(
                    (i*TILE_SIZE + 10, j*TILE_SIZE + 10),
                    f"({tile_x+dx}, {tile_y+dy})",
                    fill="red"
                )
            else:
                # Создаем красный тайл при ошибке
                error_tile = Image.new('RGB', (TILE_SIZE, TILE_SIZE), (255, 0, 0))
                err_draw = ImageDraw.Draw(error_tile)
                err_draw.text((10, 10), "X", fill="white")
                img.paste(error_tile, (i*TILE_SIZE, j*TILE_SIZE))
            
            # Задержка для соблюдения лимитов Яндекс
            time.sleep(0.1)
    
    # 4. Помечаем центр
    center_x, center_y = TILE_SIZE * 1.5, TILE_SIZE * 1.5
    draw.rectangle(
        [center_x-5, center_y-5, center_x+5, center_y+5],
        fill="blue", outline="yellow"
    )
    
    # 5. Добавляем подписи координат
    geo_text = f"Географические: {SAMARA_LAT:.6f}°N, {SAMARA_LON:.6f}°E"
    
    # Получаем картографические координаты в пикселях
    cart_x, cart_y = wgs_to_mercator(SAMARA_LON, SAMARA_LAT)
    cart_x = int(cart_x)
    cart_y = int(cart_y)
    
    cart_text = f"Картографические (EPSG:3857): {cart_x}, {cart_y}"
    
    # Общая подпись
    draw.text((10, TILE_SIZE*3 - 50), geo_text, fill="black")
    draw.text((10, TILE_SIZE*3 - 30), cart_text, fill="black")
    draw.text((10, TILE_SIZE*3 - 10), f"Уровень масштаба: z={zoom}", fill="black")
    
    img.save(output_path)
    print(f"Изображение сохранено: {output_path}")

# Генерируем для всех уровней
for z in [12, 13, 14]:
    draw_map_with_coords(z, f"samara_z{z}.png")