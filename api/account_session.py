import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError

async def create_account():

    api_id = int(input("Введите API_ID: "))
    api_hash = input("Введите API_HASH: ").strip()
    phone = input("Введите номер телефона (+79991234567): ").strip()
    name = input("Введите имя аккаунта (уникальное): ").strip()

    # Создаём временного клиента
    client = TelegramClient(StringSession(), api_id, api_hash)
    await client.connect()

    if not await client.is_user_authorized():
        print(f"📲 Отправляем код подтверждения на {phone}...")
        await client.send_code_request(phone)
        code = input("Введите код из Telegram: ")

        try:
            await client.sign_in(phone, code)
        except SessionPasswordNeededError:
            password = input("Введите пароль 2FA: ")
            await client.sign_in(password=password)

    session_str = client.session.save()
    print(session_str)

    me = await client.get_me()
    print(f"✅ Авторизация успешна! Пользователь: @{me.username or me.first_name}")


if __name__ == "__main__":
    asyncio.run(create_account())

