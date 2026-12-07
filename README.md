# 🤖 Aogiri Discord Bot

**🇷🇺 Русский** | [🇬🇧 English](#-english)

Многофункциональный Discord-бот: личные голосовые комнаты, модерация, блэкджек и автоматическая выдача роли новичкам.

## ✨ Возможности

- 🎙 **Личные голосовые комнаты.** Зайди в канал `🎙Создать комнату`, и бот создаст твою комнату и приватный текстовый канал с кнопками управления: закрыть/открыть, лимит, переименовать, передать, кикнуть.
- 🔨 **Модерация:** `!ban`, `!mute`, `!timeout` с логами в отдельные каналы.
- 🃏 **Блэкджек:** `!blackjack start` в канале `▌gamestest`.
- 🛡 **Авто-роль** `✖unverified✖` для новых участников.
- 🏓 `!ping`.

## 📋 Команды

| Команда | Описание | Кто может |
|---------|----------|-----------|
| `!ban @user причина` | Забанить участника | Модераторы |
| `!mute @user 10м причина` | Выдать роль Muted на время | Модераторы |
| `!timeout @user 1ч причина` | Тайм-аут средствами Discord | Модераторы |
| `!blackjack start` | Начать игру (вход через `+`) | Все |
| `!ping` | Проверка бота | Все |

Форматы времени: `30с`, `5м`, `2ч`, `1д`, `1н` (также `s`, `m`, `h`, `d`, `w`).

## 🚀 Установка

1. Создай бота в [Discord Developer Portal](https://discord.com/developers/applications) и скопируй токен.
2. Во вкладке **Bot** включи **Privileged Gateway Intents**: *Presence*, *Server Members*, *Message Content*.
3. Установи зависимости:
   ```bash
   pip install -r requirements.txt
   ```
4. Задай токен в переменной окружения **`TOKEN_BOT`**:
   - Linux / macOS: `export TOKEN_BOT="твой_токен"`
   - Windows (PowerShell): `$env:TOKEN_BOT="твой_токен"`
   - На хостинге добавь переменную `TOKEN_BOT` в настройках сервера.
5. Запусти:
   ```bash
   python bot.py
   ```

> ⚠️ Никогда не публикуй токен в коде и на GitHub. Если он засветился, сбрось его в Developer Portal.

## 🗂 Что нужно на сервере Discord

- Голосовой канал `🎙Создать комнату` и категория `▌Voice▐`
- Текстовый канал `▌gamestest` (для блэкджека)
- Роль `✖unverified✖` (для новых участников)
- Каналы логов: `logsban`, `logsmute`, `logstimeout`
- Роли модераторов из списка `MOD_ROLES` в `bot.py`
- Боту нужны права: управление каналами, ролями, участниками, бан и тайм-аут

---

## 🇬🇧 English

A multi-purpose Discord bot: personal voice rooms, moderation, blackjack and auto-role for new members.

### ✨ Features

- 🎙 **Personal voice rooms.** Join the `🎙Создать комнату` channel and the bot creates your room plus a private text channel with control buttons: lock/unlock, user limit, rename, transfer ownership, kick.
- 🔨 **Moderation:** `!ban`, `!mute`, `!timeout` with log channels.
- 🃏 **Blackjack:** `!blackjack start` in the `▌gamestest` channel.
- 🛡 **Auto-role** `✖unverified✖` for new members.
- 🏓 `!ping`.

### 🚀 Setup

1. Create a bot in the [Discord Developer Portal](https://discord.com/developers/applications) and copy its token.
2. Enable **Privileged Gateway Intents** (*Presence*, *Server Members*, *Message Content*) on the **Bot** tab.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set the token in the **`TOKEN_BOT`** environment variable (on a hosting panel, add `TOKEN_BOT` in the server's variables).
5. Run:
   ```bash
   python bot.py
   ```

> ⚠️ Never commit your token to GitHub. If it leaks, regenerate it in the Developer Portal.

### 👤 Credits

Made by **WarCoffee**
