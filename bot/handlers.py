"""Обработчики команд Telegram-бота «Тайный Санта»."""

from html import escape

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message

from bot import db
from bot.santa import NotEnoughParticipants, assign

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "🎅 Привет! Я бот для игры «Тайный Санта».\n\n"
        "• /new Название — создать игру\n"
        "• /join КОД — присоединиться к игре\n"
        "• /players — список участников (для организатора)\n"
        "• /draw — провести жеребьёвку (для организатора)"
    )


@router.message(Command("new"))
async def cmd_new(message: Message, command: CommandObject):
    title = (command.args or "").strip()
    if not title:
        await message.answer("Укажи название игры, например: /new Новый год в офисе")
        return
    if db.get_active_game_by_organizer(message.from_user.id):
        await message.answer(
            "У тебя уже есть активная игра. Проведи /draw, прежде чем создавать новую."
        )
        return
    code = db.create_game(title, message.from_user.id, message.from_user.full_name)
    await message.answer(
        f"✅ Игра «{escape(title)}» создана!\n\n"
        f"Код для участников: <b>{code}</b>\n"
        f"Пусть каждый напишет мне: /join {code}\n\n"
        "Когда все в сборе — жми /draw."
    )


@router.message(Command("join"))
async def cmd_join(message: Message, command: CommandObject):
    code = (command.args or "").strip().upper()
    if not code:
        await message.answer("Укажи код игры, например: /join ABC123")
        return
    game = db.get_game_by_code(code)
    if not game:
        await message.answer("Игра с таким кодом не найдена. Проверь код.")
        return
    if game["is_drawn"]:
        await message.answer("В этой игре жеребьёвка уже прошла — присоединиться нельзя.")
        return
    added = db.add_participant(
        game["id"], message.from_user.id, message.from_user.full_name
    )
    title = escape(game["title"])
    if added:
        await message.answer(f"🎉 Ты в игре «{title}»! Жди жеребьёвку.")
    else:
        await message.answer(f"Ты уже участвуешь в игре «{title}».")


@router.message(Command("players"))
async def cmd_players(message: Message):
    game = db.get_active_game_by_organizer(message.from_user.id)
    if not game:
        await message.answer("У тебя нет активной игры. Создай её: /new Название")
        return
    players = db.get_participants(game["id"])
    lines = "\n".join(f"• {escape(p['display_name'])}" for p in players)
    await message.answer(
        f"Участники игры «{escape(game['title'])}» ({len(players)}):\n{lines}"
    )


@router.message(Command("draw"))
async def cmd_draw(message: Message, bot: Bot):
    game = db.get_active_game_by_organizer(message.from_user.id)
    if not game:
        await message.answer("У тебя нет активной игры. Создай её: /new Название")
        return

    players = db.get_participants(game["id"])
    names = {p["user_id"]: p["display_name"] for p in players}
    try:
        pairs = assign(list(names))
    except NotEnoughParticipants:
        await message.answer("Нужно минимум 2 участника для жеребьёвки.")
        return

    db.save_assignments(game["id"], pairs)

    title = escape(game["title"])
    not_reached = []
    for giver_id, receiver_id in pairs.items():
        try:
            await bot.send_message(
                giver_id,
                f"🎁 В игре «{title}» ты даришь подарок: "
                f"<b>{escape(names[receiver_id])}</b>",
            )
        except Exception:
            not_reached.append(escape(names[giver_id]))

    if not_reached:
        await message.answer(
            "Жеребьёвка проведена, но не смог написать в личку: "
            + ", ".join(not_reached)
            + ".\nПопроси их написать мне /start."
        )
    else:
        await message.answer(
            "🎉 Жеребьёвка проведена! Каждому отправил его пару в личку."
        )
