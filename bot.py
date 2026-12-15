from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
BANNER_PATH = BASE_DIR / "assets" / "onyx_banner.gif"
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("onyx-welcome")


# Thông tin thành phố.
SERVER_NAME = "ONYX COMMUNITY"
DISCORD_LINK = "discord.gg/onyxcommunity"
FLIGHT_PREFIX = "ONYX"
ACCENT_COLOUR = discord.Colour.from_rgb(227, 11, 23)

# Custom emoji. Bot phải ở trong server chứa emoji; nếu không sẽ dùng emoji thường bên phải.
EMOJI_WELCOME_ABOARD = "<a:35425reddiamond:1582295841002233956>"
EMOJI_WELCOME = "<a:037:1582299324266582087>"
EMOJI_FLIGHT = "<a:13969niebieskipiorun:1582298868769357894>"
EMOJI_PASSENGER = "<a:293484crown:1582295793325572160>"
EMOJI_FALLBACKS = {
    EMOJI_WELCOME_ABOARD: "💎",
    EMOJI_WELCOME: "✨",
    EMOJI_FLIGHT: "⚡",
    EMOJI_PASSENGER: "👑",
}


def env_int(name: str, default: int | None = None) -> int | None:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} phải là một số nguyên.") from exc


TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
WELCOME_CHANNEL_ID = env_int("WELCOME_CHANNEL_ID")
TEST_GUILD_ID = env_int("TEST_GUILD_ID")
# Role tự cấp khi có người vào server. Đặt AUTO_ROLE_ID=0 để tắt.
AUTO_ROLE_ID = env_int("AUTO_ROLE_ID", 1578047186204360736)
TIMEZONE_NAME = os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh").strip()
DEFAULT_NATIONALITY = os.getenv("DEFAULT_NATIONALITY", "VIETNAM").strip() or "VIETNAM"
SERVER_STATUS = os.getenv("SERVER_STATUS", "NEWBIE").strip() or "NEWBIE"
# Để trống: bot tự đính kèm assets/onyx_banner.gif. Có link: dùng ảnh từ link đó.
BANNER_URL = os.getenv("BANNER_URL", "").strip()

if not TOKEN:
    raise RuntimeError("Thiếu DISCORD_TOKEN trong file .env hoặc Railway Variables")
if WELCOME_CHANNEL_ID is None:
    raise RuntimeError("Thiếu WELCOME_CHANNEL_ID trong file .env hoặc Railway Variables")

try:
    SERVER_TIMEZONE = ZoneInfo(TIMEZONE_NAME)
except ZoneInfoNotFoundError as exc:
    raise RuntimeError(
        f"TIMEZONE='{TIMEZONE_NAME}' không hợp lệ. Thử dùng Asia/Ho_Chi_Minh."
    ) from exc

BANNER_BYTES: bytes | None = None
if not BANNER_URL:
    if not BANNER_PATH.is_file():
        raise RuntimeError(f"Không tìm thấy banner: {BANNER_PATH}")
    BANNER_BYTES = BANNER_PATH.read_bytes()

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix=commands.when_mentioned, intents=intents)


@dataclass(slots=True)
class WelcomeData:
    member_number: int
    date_text: str
    time_text: str

    @property
    def flight_code(self) -> str:
        return f"{FLIGHT_PREFIX}-{self.member_number:04d}"


def build_welcome_data(member: discord.Member) -> WelcomeData:
    now = datetime.now(SERVER_TIMEZONE)
    return WelcomeData(
        member_number=member.guild.member_count or len(member.guild.members),
        date_text=now.strftime("%d/%m/%Y"),
        time_text=now.strftime("%H:%M"),
    )


def usable_emoji(raw: str) -> str:
    """Dùng custom emoji nếu bot thật sự thấy nó, nếu không thì dùng emoji thường."""
    custom = bot.get_emoji(discord.PartialEmoji.from_str(raw).id)
    return raw if custom is not None and custom.available else EMOJI_FALLBACKS[raw]


def build_welcome_view(member: discord.Member, data: WelcomeData) -> discord.ui.LayoutView:
    """Banner Onyx ở trên, toàn bộ thông tin là chữ ngay bên dưới."""
    display_name = discord.utils.escape_markdown(member.display_name)
    username = discord.utils.escape_markdown(member.name)

    view = discord.ui.LayoutView(timeout=None)
    container = discord.ui.Container(accent_colour=ACCENT_COLOUR)

    gallery = discord.ui.MediaGallery()
    gallery.add_item(
        media=BANNER_URL or f"attachment://{BANNER_PATH.name}",
        description="Onyx Community",
    )
    container.add_item(gallery)

    container.add_item(
        discord.ui.Section(
            discord.ui.TextDisplay(
                f"## {usable_emoji(EMOJI_WELCOME_ABOARD)} WELCOME ABOARD\n"
                f"{usable_emoji(EMOJI_WELCOME)} **Chào mừng {member.mention} đã đến với Onyx Community!**"
            ),
            accessory=discord.ui.Thumbnail(media=member.display_avatar.url),
        )
    )
    container.add_item(discord.ui.Separator())
    container.add_item(
        discord.ui.TextDisplay(
            f"{usable_emoji(EMOJI_PASSENGER)} **Hành khách:** {display_name}\n"
            f"**Username:** {username}\n"
            f"**User ID:** `{member.id}`\n"
            f"**Quốc tịch:** {DEFAULT_NATIONALITY}\n"
            f"**Thành viên thứ:** `#{data.member_number}`"
        )
    )
    container.add_item(discord.ui.Separator())
    container.add_item(
        discord.ui.TextDisplay(
            f"{usable_emoji(EMOJI_FLIGHT)} **Chuyến bay:** `{data.flight_code}`\n"
            f"**Từ:** DISCORD\n"
            f"**Đến:** {SERVER_NAME}\n"
            f"**Trạng thái:** {SERVER_STATUS}\n"
            f"**Ngày:** {data.date_text}\n"
            f"**Giờ lên máy bay:** {data.time_text}"
        )
    )
    container.add_item(discord.ui.Separator())
    container.add_item(discord.ui.TextDisplay(f"-# https://{DISCORD_LINK}"))
    view.add_item(container)
    return view


def build_message(member: discord.Member) -> dict:
    """Nội dung gửi đi, dùng chung cho welcome thật và /testwelcome."""
    message = {
        "view": build_welcome_view(member, build_welcome_data(member)),
        "allowed_mentions": discord.AllowedMentions(users=True, roles=False, everyone=False),
    }
    if BANNER_BYTES is not None:
        message["file"] = discord.File(BytesIO(BANNER_BYTES), filename=BANNER_PATH.name)
    return message


async def get_welcome_channel(guild: discord.Guild) -> discord.abc.Messageable | None:
    channel = guild.get_channel(WELCOME_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(WELCOME_CHANNEL_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            log.exception("Không tìm thấy hoặc không truy cập được welcome channel")
            return None

    if getattr(channel, "guild", guild).id != guild.id:
        log.error("WELCOME_CHANNEL_ID không thuộc server %s", guild.name)
        return None
    return channel


async def send_welcome(member: discord.Member, channel: discord.abc.Messageable) -> None:
    await channel.send(**build_message(member))


@bot.event
async def on_ready() -> None:
    if not getattr(bot, "_onyx_synced", False):
        try:
            if TEST_GUILD_ID:
                guild_object = discord.Object(id=TEST_GUILD_ID)
                bot.tree.copy_global_to(guild=guild_object)
                await bot.tree.sync(guild=guild_object)
                log.info("Đã sync slash command cho test server %s", TEST_GUILD_ID)
            else:
                await bot.tree.sync()
                log.info("Đã sync slash command global")
            bot._onyx_synced = True
        except discord.HTTPException:
            log.exception("Không sync được slash command")

    log.info("Bot online: %s (ID: %s)", bot.user, bot.user.id if bot.user else "?")


async def give_auto_role(member: discord.Member) -> None:
    if not AUTO_ROLE_ID or member.bot:
        return

    role = member.guild.get_role(AUTO_ROLE_ID)
    if role is None:
        log.error("Không tìm thấy role AUTO_ROLE_ID=%s trong server", AUTO_ROLE_ID)
        return

    try:
        await member.add_roles(role, reason="Tự cấp role khi vào server")
        log.info("Đã cấp role %s cho %s", role.name, member)
    except discord.Forbidden:
        log.error(
            "Không cấp được role %s: bot cần quyền Manage Roles và role của bot phải nằm cao hơn",
            role.name,
        )
    except discord.HTTPException:
        log.exception("Discord API lỗi khi cấp role cho %s", member)


@bot.event
async def on_member_join(member: discord.Member) -> None:
    await give_auto_role(member)

    channel = await get_welcome_channel(member.guild)
    if channel is None:
        return

    try:
        await send_welcome(member, channel)
        log.info("Đã gửi welcome cho %s", member)
    except discord.Forbidden:
        log.exception("Bot thiếu quyền gửi tin nhắn hoặc đính kèm file")
    except discord.HTTPException:
        log.exception("Discord API lỗi khi gửi welcome")
    except Exception:
        log.exception("Lỗi không xác định khi tạo welcome")


@bot.tree.command(name="testwelcome", description="Xem thử tin nhắn welcome của bạn")
@app_commands.guild_only()
async def test_welcome(interaction: discord.Interaction) -> None:
    if not isinstance(interaction.user, discord.Member):
        await interaction.response.send_message("Lệnh này chỉ dùng trong server.", ephemeral=True)
        return

    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message(
            "Bạn cần quyền **Manage Server** để dùng lệnh này.",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        await interaction.followup.send(ephemeral=True, **build_message(interaction.user))
    except Exception:
        log.exception("Lỗi khi chạy /testwelcome")
        await interaction.followup.send(
            "Không tạo được welcome. Hãy xem Deploy Logs trên Railway.",
            ephemeral=True,
        )


bot.run(TOKEN, log_handler=None)
