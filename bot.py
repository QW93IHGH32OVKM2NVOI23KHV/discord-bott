# ========================
# 📦 IMPORTS & SETUP
# ========================
import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from flask import Flask
from threading import Thread

# ========================
# 🌐 KEEP-ALIVE SERVER
# ========================
app = Flask('')

@app.route('/')
def home():
    return "Bot is running!"

def keep_alive():
    Thread(target=lambda: app.run(host="0.0.0.0", port=8080)).start()

# ========================
# 🤖 DISCORD BOT SETUP
# ========================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

POINTS_FILE = "points.json"

# ========================
# 📊 POINTS HANDLING
# ========================
def load_points():
    if os.path.exists(POINTS_FILE):
        with open(POINTS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_points(data):
    with open(POINTS_FILE, "w") as f:
        json.dump(data, f, indent=4)

points = load_points()

# ========================
# 🎖️ RANK ROLES & LEVELS
# ========================
RANKS = [
    {"role_id": 1355654519786180699, "level": 1, "name": "PVT"},
    {"role_id": 1375561802729000990, "level": 5, "name": "PVT II"},
    {"role_id": 1375562007654436874, "level": 10, "name": "PVT I"},
    {"role_id": 1375562936269148180, "level": 20, "name": "CPL"},
    {"role_id": 1355654330975391814, "level": 35, "name": "SGT"}
]

LEVEL_REQUIREMENTS = {
    1: 100,
    5: 167,
    10: 226,
    20: 341,
    35: 557
}

# ========================
# 💬 MESSAGE EVENT
# ========================
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    user_id = str(message.author.id)
    if user_id not in points:
        points[user_id] = {"points": 0, "level": 0}

    points[user_id]["points"] += 1
    user_points = points[user_id]["points"]

    new_level = 0
    for level, required in LEVEL_REQUIREMENTS.items():
        if user_points >= required:
            new_level = level

    if new_level > points[user_id]["level"]:
        points[user_id]["level"] = new_level
        save_points(points)

        await message.channel.send(f"🎉 {message.author.mention} ranked up to level {new_level}!")

        guild = message.guild
        for rank in RANKS:
            role = guild.get_role(rank["role_id"])
            if not role:
                continue

            if rank["level"] == new_level:
                await message.author.add_roles(role)
                await message.channel.send(f"🪖 {message.author.mention} earned **{rank['name']}**!")
            elif rank["level"] < new_level:
                if role in message.author.roles:
                    continue
            else:
                if role in message.author.roles:
                    await message.author.remove_roles(role)

    save_points(points)
    await bot.process_commands(message)

# ========================
# 🧮 SLASH COMMANDS
# ========================
@bot.tree.command(name="leaderboard", description="Show the top ranked members")
async def leaderboard(interaction: discord.Interaction):
    sorted_points = sorted(points.items(), key=lambda x: x[1]["points"], reverse=True)
    msg = "**🏆 Leaderboard 🏆**\n"
    for i, (user_id, data) in enumerate(sorted_points[:10], start=1):
        user = await bot.fetch_user(int(user_id))
        msg += f"{i}. {user.name} - {data['points']} points (Lvl {data['level']})\n"
    await interaction.response.send_message(msg)

# ========================
# 🧑‍✈️ STAFF COMMANDS
# ========================
@bot.tree.command(name="addpoints", description="Add points to a user (Staff only)")
@app_commands.describe(member="The member to add points to", amount="How many points to add")
async def addpoints(interaction: discord.Interaction, member: discord.Member, amount: int):
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message("🚫 You don’t have permission to use this.", ephemeral=True)
        return

    user_id = str(member.id)
    if user_id not in points:
        points[user_id] = {"points": 0, "level": 0}

    points[user_id]["points"] += amount
    save_points(points)
    await interaction.response.send_message(f"✅ Added {amount} points to {member.mention}.")

@bot.tree.command(name="resetpoints", description="Reset points for all users or one (Staff only)")
@app_commands.describe(target="Type 'all' to reset everyone, or mention a member")
async def resetpoints(interaction: discord.Interaction, target: str):
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message("🚫 You don’t have permission to use this.", ephemeral=True)
        return

    guild = interaction.guild

    if target.lower() == "all":
        for user_id in points.keys():
            points[user_id]["points"] = 0
            points[user_id]["level"] = 0

        for rank in RANKS:
            role = guild.get_role(rank["role_id"])
            if role:
                for member in role.members:
                    await member.remove_roles(role)

        save_points(points)
        await interaction.response.send_message("♻️ All points and roles have been reset!")
    else:
        await interaction.response.send_message("❌ Invalid usage. Use `/resetpoints all`")

# ========================
# 🧪 TEST COMMAND
# ========================
@bot.tree.command(name="test", description="Test if the bot and commands are working")
async def test(interaction: discord.Interaction):
    await interaction.response.send_message("✅ Bot is online and commands are working!")

# ========================
# 🚀 STARTUP
# ========================
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user}")
    print("✅ Slash commands synced.")

# ========================
# 🟢 RUN BOT
# ========================
keep_alive()

# Securely load your bot token from Railway (or .env)
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise ValueError("❌ DISCORD_TOKEN environment variable not set!")
bot.run(TOKEN)