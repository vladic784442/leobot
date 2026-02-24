import vk_api
from vk_api.longpoll import VkLongPoll, VkEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
import requests
from bs4 import BeautifulSoup
import time
import threading

# ------------------ Настройки ------------------
TOKEN = "vk1.a.wX-tj-hm4FwEHdxnarhH5C53AieU10o7wp_MCKVlBSahJAtH_-yt0HZPIE10Homv1bLq8I-Y-gPW8yCY3lu9fO642aZY62ItDdB_Hep454bdpUaQHZUByGR7llVeQgJanpophCCmmgRNFP7U6_KfWl0fbrcBcWFS3Qp-eSITMKbyKxNJPxdop3ycgNUj2WVzB9lEeKH1Hhr9BVstQdVxOg"
SELF_PING_URL = "https://leobot-vfpb.onrender.com"  # <-- сюда вставь URL хостинга для автопинга

# ------------------ VK Инициализация ------------------
vk = vk_api.VkApi(token=TOKEN)
api = vk.get_api()
longpoll = VkLongPoll(vk)

# ------------------ Хранилище ссылок ------------------
user_links = {}  # user_id: {url: last_post_id}

# ------------------ Кнопки ------------------
def get_main_keyboard():
    kb = VkKeyboard(one_time=False)
    kb.add_button("Добавить ссылку", color=VkKeyboardColor.POSITIVE)
    kb.add_button("Мои ссылки", color=VkKeyboardColor.PRIMARY)
    kb.add_line()
    kb.add_button("Удалить ссылку", color=VkKeyboardColor.NEGATIVE)
    kb.add_button("Помощь", color=VkKeyboardColor.SECONDARY)
    return kb.get_keyboard()

# ------------------ Отправка сообщения ------------------
def send_msg(user_id, text, kb=True):
    api.messages.send(
        user_id=user_id,
        message=text,
        random_id=0,
        keyboard=get_main_keyboard() if kb else None
    )

# ------------------ Парсинг форума ------------------
def get_last_post_id(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        topic = soup.select_one(".structItem--thread")
        if not topic:
            return None
        return topic["data-thread-id"]
    except:
        return None

# ------------------ Фоновый мониторинг форума ------------------
def monitor():
    while True:
        for user_id, links in user_links.items():
            for url in links:
                last_seen = links[url]
                current = get_last_post_id(url)

                if current is None:
                    continue

                if last_seen is None:
                    user_links[user_id][url] = current
                elif current != last_seen:
                    user_links[user_id][url] = current
                    send_msg(user_id, f"🔔 Новое сообщение!\n{url}")

        time.sleep(60)  # проверка форума каждые 60 секунд

# ------------------ Автопинг для бесплатного хостинга ------------------
def autoping():
    while True:
        try:
            requests.get(SELF_PING_URL, timeout=10)
            print("✅ Автопинг прошёл успешно")
        except:
            print("⚠ Не удалось выполнить автопинг")
        time.sleep(600)  # каждые 10 минут

# ------------------ Запуск потоков ------------------
threading.Thread(target=monitor, daemon=True).start()
threading.Thread(target=autoping, daemon=True).start()

# ------------------ Обработка сообщений ------------------
def process_message(user_id, text):
    text_low = text.strip().lower()

    # Приветствие
    if text_low in ("начать", "start", "привет"):
        send_msg(user_id,
                 "Привет, я Лео — твой друг по форуму!\n"
                 "Список команд: /help")
        return

    # Команда /help
    if text_low in ("/help", "помощь"):
        send_msg(
            user_id,
            "📘 Команды:\n"
            "/add <ссылка> — добавить раздел\n"
            "/list — показать ссылки\n"
            "/remove <номер> — удалить ссылку\n\n"
            "Также можно использовать кнопки."
        )
        return

    # Кнопка "Добавить ссылку"
    if text_low == "добавить ссылку":
        send_msg(user_id, "Отправьте ссылку в формате:\n/add <url>")
        return

    # Добавление ссылки
    if text_low.startswith("/add "):
        url = text.split(" ", 1)[1]
        if user_id not in user_links:
            user_links[user_id] = {}
        user_links[user_id][url] = None
        send_msg(user_id, f"Добавлено в мониторинг:\n{url}")
        return

    # Кнопка "Мои ссылки"
    if text_low in ("/list", "мои ссылки"):
        if user_id not in user_links or not user_links[user_id]:
            send_msg(user_id, "У вас нет отслеживаемых ссылок.")
            return

        msg = "📋 Твои ссылки:\n"
        for i, url in enumerate(user_links[user_id].keys(), 1):
            msg += f"{i}. {url}\n"
        send_msg(user_id, msg)
        return

    # Кнопка "Удалить ссылку"
    if text_low == "удалить ссылку":
        send_msg(user_id, "Напиши:\n/remove <номер>")
        return

    # Удаление ссылки
    if text_low.startswith("/remove "):
        if user_id not in user_links:
            send_msg(user_id, "У вас нет ссылок.")
            return

        try:
            idx = int(text_low.split()[1]) - 1
            url = list(user_links[user_id].keys())[idx]
            del user_links[user_id][url]
            send_msg(user_id, f"Удалено:\n{url}")
        except:
            send_msg(user_id, "Неверный номер.")
        return

    # Неизвестная команда
    send_msg(user_id, "Не понимаю команду. Напиши /help")

# ------------------ Главный цикл ------------------
for event in longpoll.listen():
    if event.type == VkEventType.MESSAGE_NEW and event.to_me:
        process_message(event.user_id, event.text)
