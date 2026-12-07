import asyncio
import os
import random
import sys
from datetime import timedelta

import discord
from discord.ext import commands

# ==================== Settings ====================

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

VOICE_CREATOR_CHANNEL = "🎙Создать комнату"
VOICE_CATEGORY = "▌Voice▐"
GAMETEST_CHANNEL_NAME = "▌gamestest"
UNVERIFIED_ROLE = "✖unverified✖"
DEFAULT_LOG_CHANNEL = "logsvoice"

AOGIRI_ICON_URL = "https://i.imgur.com/5hlGdqH.png"

MOD_ROLES = [
    "﴾𐕣﴿ CHAOS:HEAD ﴾𐕣﴿",
    "﴾♱﴿  PROGENITOR ﴾♱﴿",
    "✿ Curator",
    "✪ Administration",
    "★ Moderator",
    "✩ Support",
]

# {owner_id: voice_channel_id}
user_voice_channels = {}
# {voice_channel_id: text_channel_id}
voice_to_text = {}


# ==================== General ====================

def has_mod_role(member):
    return any(role.name in MOD_ROLES for role in member.roles)


def parse_duration(duration_str):
    mapping = {
        "с": "seconds", "s": "seconds",
        "м": "minutes", "m": "minutes",
        "ч": "hours", "h": "hours",
        "д": "days", "d": "days",
        "н": "weeks", "w": "weeks",
    }
    num = "".join(filter(str.isdigit, duration_str))
    unit = "".join(filter(str.isalpha, duration_str)).lower()
    if not num or unit not in mapping:
        return None
    return timedelta(**{mapping[unit]: int(num)})


async def log_event(guild, message, channel_name=DEFAULT_LOG_CHANNEL):
    log_channel = discord.utils.get(guild.text_channels, name=channel_name)
    if log_channel:
        await log_channel.send(message)


async def delayed_delete(message, delay=7):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except discord.HTTPException:
        pass


async def reply_and_delete(ctx, content, delay=7):
    reply = await ctx.send(content)
    asyncio.create_task(delayed_delete(reply, delay))
    asyncio.create_task(delayed_delete(ctx.message, delay))


# ==================== Check ====================

@bot.event
async def on_ready():
    print(f"Бот {bot.user} запущен!")


@bot.event
async def on_member_join(member):
    role = discord.utils.get(member.guild.roles, name=UNVERIFIED_ROLE)
    if role:
        await member.add_roles(role)
        print(f"Роль {role.name} выдана участнику {member.name}")
    else:
        print("Роль для новых участников не найдена")


@bot.command()
async def ping(ctx):
    await reply_and_delete(ctx, "+")


# ==================== Blackjack ====================

SUITS = ["♠️", "♥️", "♦️", "♣️"]
RANKS = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
    "7": 7, "8": 8, "9": 9, "10": 10,
    "J": 10, "Q": 10, "K": 10, "A": 11,
}


def calculate_hand_value(hand):
    value = sum(card[1] for card in hand)
    aces = sum(1 for card in hand if card[0].startswith("A"))
    while value > 21 and aces:
        value -= 10
        aces -= 1
    return value


class BlackjackGame:
    def __init__(self, players):
        self.deck = [(f"{rank}{suit}", value) for rank, value in RANKS.items() for suit in SUITS]
        random.shuffle(self.deck)
        self.players = {user: {"hand": [], "value": 0, "stood": False} for user in players}
        self.dealer = {"hand": [], "value": 0}

    def deal_initial(self):
        for player in self.players:
            self.hit(player)
            self.hit(player)
        self.hit("dealer")
        self.hit("dealer")

    def hit(self, who):
        card = self.deck.pop()
        target = self.dealer if who == "dealer" else self.players[who]
        target["hand"].append(card)
        target["value"] = calculate_hand_value(target["hand"])

    def dealer_play(self):
        while self.dealer["value"] < 17:
            self.hit("dealer")


class PlayerTurn(discord.ui.View):
    def __init__(self, user):
        super().__init__(timeout=30)
        self.user = user
        self.response = None

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user != self.user:
            await interaction.response.send_message("Это не ваш ход!", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="HIT", style=discord.ButtonStyle.green)
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.response = "hit"
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="STAND", style=discord.ButtonStyle.red)
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.response = "stand"
        await interaction.response.defer()
        self.stop()


@bot.command()
async def blackjack(ctx, arg: str = None):
    if arg != "start":
        return

    if ctx.channel.name != GAMETEST_CHANNEL_NAME:
        await ctx.send(f"Команда доступна только в канале {GAMETEST_CHANNEL_NAME}.")
        return

    await ctx.send("🃏 Идёт набор игроков! Напишите + для входа. 15 секунд.")

    players = {}
    loop = asyncio.get_running_loop()
    start = loop.time()

    def join_check(m):
        return m.channel == ctx.channel and not m.author.bot and m.content.strip() == "+"

    while loop.time() - start < 15:
        try:
            msg = await bot.wait_for("message", check=join_check, timeout=1.0)
        except asyncio.TimeoutError:
            continue
        if msg.author.id not in players:
            players[msg.author.id] = msg.author
            await ctx.send(f"{msg.author.mention} присоединился!")

    if not players:
        await ctx.send("❌ Игра отменена. Никто не вошёл.")
        return

    game = BlackjackGame(players.values())
    game.deal_initial()

    for user, data in game.players.items():
        cards = " | ".join(card[0] for card in data["hand"])
        await ctx.send(f"{user.mention}, твои карты: {cards}. Сумма: {data['value']}")

    for user in game.players:
        data = game.players[user]
        while data["value"] < 21 and not data["stood"]:
            view = PlayerTurn(user)
            cards = " | ".join(c[0] for c in data["hand"])
            await ctx.send(f"{user.mention}, твои карты: {cards}. Сумма: {data['value']}", view=view)
            await view.wait()

            if view.response == "hit":
                game.hit(user)
                if data["value"] > 21:
                    await ctx.send(f"💥 {user.mention} перебрал! ({data['value']})")
            else:
                # STAND или время вышло
                data["stood"] = True

    game.dealer_play()
    dealer_cards = " | ".join(card[0] for card in game.dealer["hand"])
    await ctx.send(f"🕵️‍♂️ Дилер показывает: {dealer_cards}. Сумма: {game.dealer['value']}")

    d_val = game.dealer["value"]
    for user, data in game.players.items():
        p_val = data["value"]
        if p_val > 21:
            result = "❌ Проигрыш (перебор)"
        elif d_val > 21 or p_val > d_val:
            result = "✅ Победа!"
        elif p_val == d_val:
            result = "⚖️ Ничья."
        else:
            result = "❌ Проигрыш."
        await ctx.send(f"{user.mention}: {result}")


# ==================== Moderation ====================

@bot.command()
async def ban(ctx, member: discord.Member, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return
    try:
        await member.ban(reason=reason)
    except discord.HTTPException as e:
        await reply_and_delete(ctx, f"Ошибка: {e}")
        return
    await reply_and_delete(ctx, f"{member.mention} был забанен. Причина: {reason}")
    await log_event(ctx.guild, f"🔨 {ctx.author.mention} забанил {member.mention}. Причина: {reason}", "logsban")


@bot.command()
async def mute(ctx, member: discord.Member, duration: str, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return

    delta = parse_duration(duration)
    if not delta:
        await reply_and_delete(ctx, "Неверный формат длительности. Используй 60с, 5м, 1ч и т.п.")
        return

    mute_role = discord.utils.get(ctx.guild.roles, name="Muted")
    if not mute_role:
        mute_role = await ctx.guild.create_role(name="Muted")
        for channel in ctx.guild.channels:
            if isinstance(channel, discord.TextChannel):
                await channel.set_permissions(mute_role, send_messages=False)
            elif isinstance(channel, discord.VoiceChannel):
                await channel.set_permissions(mute_role, speak=False)

    await member.add_roles(mute_role, reason=reason)
    await reply_and_delete(ctx, f"{member.mention} был замучен на {duration}. Причина: {reason}")
    await log_event(ctx.guild, f"🔇 {ctx.author.mention} замутил {member.mention} на {duration}. Причина: {reason}", "logsmute")

    await asyncio.sleep(delta.total_seconds())
    if mute_role in member.roles:
        await member.remove_roles(mute_role, reason="Время мута истекло")


@bot.command()
async def timeout(ctx, member: discord.Member, duration: str, *, reason="Без причины"):
    if not has_mod_role(ctx.author):
        await reply_and_delete(ctx, "У тебя нет прав на использование этой команды.")
        return

    delta = parse_duration(duration)
    if not delta:
        await reply_and_delete(ctx, "Неверный формат длительности. Используй 60с, 5м, 1ч и т.п.")
        return

    try:
        await member.timeout(delta, reason=reason)
        await reply_and_delete(ctx, f"{member.mention} получил тайм-аут на {duration}. Причина: {reason}")
        await log_event(ctx.guild, f"⏲ {ctx.author.mention} дал тайм-аут {member.mention} на {duration}. Причина: {reason}", "logstimeout")
    except Exception as e:
        await reply_and_delete(ctx, f"Ошибка: {e}")


# ==================== Private rooms ====================

class VoiceControlButtons(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=None)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Это не твоя комната.", ephemeral=True)
            return False
        return True

    def _message_check(self, interaction):
        def check(msg):
            return msg.author == interaction.user and msg.channel == interaction.channel
        return check

    @discord.ui.button(label="🔒 Закрыть/Открыть", style=discord.ButtonStyle.red)
    async def toggle_lock(self, interaction: discord.Interaction, button: discord.ui.Button):
        cid = user_voice_channels.get(interaction.user.id)
        channel = interaction.guild.get_channel(cid) if cid else None
        if not channel:
            return await interaction.response.send_message("Ты не владеешь комнатой.", ephemeral=True)

        perms = channel.overwrites_for(interaction.guild.default_role)
        if perms.connect is False:
            perms.connect = True
            await interaction.response.send_message("🔓 Комната теперь открыта.", ephemeral=True)
        else:
            perms.connect = False
            await interaction.response.send_message("🔒 Комната теперь закрыта.", ephemeral=True)
        await channel.set_permissions(interaction.guild.default_role, overwrite=perms)

    @discord.ui.button(label="👥 Лимит", style=discord.ButtonStyle.blurple)
    async def set_limit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Напиши новый лимит (число, 0 = без лимита):", ephemeral=True)
        try:
            msg = await bot.wait_for("message", check=self._message_check(interaction), timeout=30)
            limit = max(0, min(99, int(msg.content)))
            cid = user_voice_channels.get(interaction.user.id)
            channel = interaction.guild.get_channel(cid) if cid else None
            if not channel:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)
            await channel.edit(user_limit=limit)
            await msg.delete()
            await interaction.followup.send(f"👥 Лимит установлен: {limit}", ephemeral=True)
        except Exception:
            await interaction.followup.send("⚠️ Ошибка или время ожидания истекло.", ephemeral=True)

    @discord.ui.button(label="✏️ Переименовать", style=discord.ButtonStyle.green)
    async def rename(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Напиши новое название комнаты:", ephemeral=True)
        try:
            msg = await bot.wait_for("message", check=self._message_check(interaction), timeout=30)
            new_name = msg.content[:100]
            cid = user_voice_channels.get(interaction.user.id)
            channel = interaction.guild.get_channel(cid) if cid else None
            if not channel:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)
            await channel.edit(name=new_name)
            await msg.delete()
            await interaction.followup.send(f"✏️ Название изменено: {new_name}", ephemeral=True)
        except Exception:
            await interaction.followup.send("⚠️ Ошибка или время ожидания истекло.", ephemeral=True)

    @discord.ui.button(label="🔁 Передать", style=discord.ButtonStyle.gray)
    async def transfer(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Упомяни пользователя для передачи комнаты:", ephemeral=True)
        try:
            msg = await bot.wait_for("message", check=self._message_check(interaction), timeout=30)
            if not msg.mentions:
                return await interaction.followup.send("⚠️ Упомяни пользователя!", ephemeral=True)

            new_owner = msg.mentions[0]
            if new_owner.bot:
                return await interaction.followup.send("⚠️ Бот не может быть владельцем.", ephemeral=True)

            cid = user_voice_channels.get(interaction.user.id)
            channel = interaction.guild.get_channel(cid) if cid else None
            if not channel:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)

            await channel.set_permissions(new_owner, connect=True, manage_channels=True)
            await channel.set_permissions(interaction.user, overwrite=None)
            del user_voice_channels[interaction.user.id]
            user_voice_channels[new_owner.id] = cid
            self.owner_id = new_owner.id

            text_id = voice_to_text.get(cid)
            text_channel = interaction.guild.get_channel(text_id) if text_id else None
            if text_channel:
                await text_channel.set_permissions(new_owner, read_messages=True, send_messages=True)

            await msg.delete()
            await interaction.followup.send(f"🔁 Комната передана {new_owner.mention}", ephemeral=True)
        except Exception:
            await interaction.followup.send("⚠️ Ошибка или время ожидания истекло.", ephemeral=True)

    @discord.ui.button(label="🚫 Кикнуть", style=discord.ButtonStyle.danger)
    async def kick_member(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Упомяни пользователя, которого хочешь кикнуть из комнаты:", ephemeral=True)
        try:
            msg = await bot.wait_for("message", check=self._message_check(interaction), timeout=30)
            if not msg.mentions:
                return await interaction.followup.send("⚠️ Упомяни пользователя!", ephemeral=True)

            target = msg.mentions[0]
            if target.bot or target.id == interaction.user.id:
                return await interaction.followup.send("⚠️ Нельзя кикнуть себя или бота.", ephemeral=True)

            cid = user_voice_channels.get(interaction.user.id)
            vc = interaction.guild.get_channel(cid) if cid else None
            if not vc:
                return await interaction.followup.send("Комната не найдена.", ephemeral=True)

            if target not in vc.members:
                return await interaction.followup.send("⚠️ Этот пользователь не в твоей комнате.", ephemeral=True)

            await target.move_to(None)
            await msg.delete()
            await interaction.followup.send(f"🚫 {target.mention} кикнут из комнаты.", ephemeral=True)
        except Exception:
            await interaction.followup.send("⚠️ Ошибка или время ожидания истекло.", ephemeral=True)


async def delete_room(guild, voice_channel_id):
    """Удаляет голосовой канал, связанный текстовый и запись о владельце."""
    voice = guild.get_channel(voice_channel_id)
    if voice:
        try:
            await voice.delete(reason="Комната пуста")
        except discord.HTTPException:
            pass

    text_id = voice_to_text.pop(voice_channel_id, None)
    text = guild.get_channel(text_id) if text_id else None
    if text:
        try:
            await text.delete(reason="Комната удалена")
        except discord.HTTPException:
            pass

    for uid in [uid for uid, cid in user_voice_channels.items() if cid == voice_channel_id]:
        del user_voice_channels[uid]


@bot.event
async def on_voice_state_update(member, before, after):
    guild = member.guild

    # 1. If user was disconnected from room, delete room
    if before.channel and before.channel.id in user_voice_channels.values():
        if len(before.channel.members) == 0:
            await delete_room(guild, before.channel.id)

    # 2. If went to channel of creation
    create_channel = discord.utils.get(guild.voice_channels, name=VOICE_CREATOR_CHANNEL)
    if not (after.channel and create_channel and after.channel.id == create_channel.id):
        return

    # If room exist turn user in
    existing_id = user_voice_channels.get(member.id)
    existing = guild.get_channel(existing_id) if existing_id else None
    if existing:
        await member.move_to(existing)
        return

    category = discord.utils.get(guild.categories, name=VOICE_CATEGORY)

    voice_channel = await guild.create_voice_channel(
        name=f"🔊┃{member.name}",
        category=category,
        reason="Создание личной комнаты",
    )
    await voice_channel.set_permissions(member, connect=True, manage_channels=True)
    await member.move_to(voice_channel)
    user_voice_channels[member.id] = voice_channel.id

    text_channel = await guild.create_text_channel(
        name=f"🔊┃{member.name}",
        category=category,
        overwrites={
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            member: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        },
    )
    voice_to_text[voice_channel.id] = text_channel.id

    embed = discord.Embed(
        title="☠️ Комната Аогири создана",
        description="Ты владелец этой комнаты. Используй кнопки ниже, чтобы управлять ею, как лидер Аогири.",
        color=discord.Color.dark_red(),
    )
    embed.set_thumbnail(url=AOGIRI_ICON_URL)
    embed.set_footer(text="☯️ Tokyo Ghoul: Aogiri Tree — контроль через хаос")

    view = VoiceControlButtons(owner_id=member.id)
    await text_channel.send(content=member.mention, embed=embed, view=view)


# ==================== Start ====================

if __name__ == "__main__":
    token = os.getenv("TOKEN_BOT")
    if not token:
        sys.exit("Ошибка: переменная окружения TOKEN_BOT не задана.")
    bot.run(token)
