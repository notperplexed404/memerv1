import sqlite3
from discord.ext import tasks
import threading
import flask
from flask import request
from discord.ext import commands
import discord
import asyncio
import hashlib
# Discord bot setup
import asyncio
from quart import Quart, request, jsonify
from discord.ext import commands
import discord
import requests
import dotenv
import os
dotenv.load_dotenv()
# Config
auth_tok = hashlib.sha256(b"DETECT-CAMEL-19381-201").hexdigest() # type: ignore
AUTH_TOKENS = {auth_tok}  # Replace with your actual tokens
print(AUTH_TOKENS)
bot_token = os.getenv("BOT_TOKEN")




# Discord bot setup
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# Quart app setup
app = Quart(__name__)

def is_authorized(token):
    return token in AUTH_TOKENS

@app.route('/api/<token>/ban', methods=['POST'])
async def api_ban(token):
    if not is_authorized(token):
        return jsonify({"error": "Unauthorized"}, 403)

    data = await request.get_json()
    user_id = int(data.get("user_id"))
    guild_id = int(data.get("guild_id"))
    reason = data.get("reason", "Banned via API")

    guild = bot.get_guild(guild_id)
    if not guild:
        return jsonify({"error": "Guild not found"}, 404)

    try:
        await guild.ban(discord.Object(id=user_id), reason=reason)
        return jsonify({"status": "success", "message": f"Banned {user_id} from {guild_id}"})
    except Exception as e:
        return jsonify({"error": str(e)}, 500)

@app.route('/api/<token>/say', methods=['POST'])
async def api_say(token):
    if not is_authorized(token):
        return jsonify({"error": "Unauthorized"}, 403)

    data = await request.get_json()
    channel_id = int(data.get("channel_id"))
    message = data.get("message")

    if not message:
        return jsonify({"error": "Missing message"}, 400)

    channel = bot.get_channel(channel_id)
    if not channel:
        return jsonify({"error": "Channel not found"}, 404)

    try:
        await channel.send(message) # type: ignore
        return jsonify({"status": "success", "message": "Message sent"})
    except Exception as e:
        return jsonify({"error": str(e)}, 500)
# Add other endpoints (giverole, removerole, say, etc.) the same way

@app.route('/api/<token>/nukev1',  methods=['POST']) # type: ignore
async def nukev1(token):
    if not is_authorized(token=token):
        return jsonify({"status": "error", "message": "Unauthorized to run this command"})
    data = await request.get_json()
    GUILD_ID = int(data.get("guild_id"))
    guild = bot.get_guild(GUILD_ID)
    deleted = []

    for channel in guild.channels: # type: ignore
        try:
            #type: ignore
            await channel.delete()
            if channel == guild.rules_channel: # pyright: ignore[reportOptionalMemberAccess]
               continue
            if channel == guild.public_updates_channel: # type: ignore
                continue
            if channel == guild.system_channel: # type: ignore
                continue
            t = await guild.create_text_channel("NUKED-11") # type: ignore
            await t.send("GET NUKED HIIIIII ")


            deleted.append(channel.name)
        except Exception as e:
            print(f"Could not delete {channel.name}: {e}")

    try:
        await channel.send(message) # type: ignore
        return jsonify({"status": "success", "message": "Nuker V1 Sucsess!"})
    except Exception as e:
        return jsonify({"error": str(e)}, 500)


@bot.command(name="meme")
async def meme(ctx):   # <-- use ctx here
    # Fetch meme from API
    response = requests.get("https://meme-api.com/gimme")
    data = response.json()

    # Build embed
    embed = discord.Embed(
        title=data["title"],
        url=data["postLink"],
        color=discord.Color.random()
    )
    embed.set_image(url=data["url"])
    embed.set_footer(text=f"From r/{data['subreddit']}")

    # Send embed to the channel
    await ctx.send(embed=embed)   # <-- ctx.send instead of message.channel.send


@bot.event # type: ignore
async def on_ready():
    print(f"[INFO]: Open as {bot.user}")

# Setup command
@bot.command(name="setup")
async def setup(ctx):
    global auto_channel_id
    auto_channel_id = ctx.channel.id  # Save the channel where command was run
    await ctx.send(f"✅ AutoMeme channel set to: {ctx.channel.mention}")

# Auto meme loop
@tasks.loop(minutes=10) 
async def auto_meme():
    global auto_channel_id
    if auto_channel_id:
        channel = bot.get_channel(auto_channel_id)
        if channel:
            try:
                response = requests.get("https://meme-api.com/gimme")
                data = response.json()

                embed = discord.Embed(
                    title=data["title"],
                    url=data["postLink"],
                    color=discord.Color.random()
                )
                embed.set_image(url=data["url"])
                embed.set_footer(text=f"From r/{data['subreddit']}")

                await channel.send(embed=embed) # type: ignore
            except Exception as e:
                print("Error fetching meme:", e)

# Start loop when bot is ready

# --- Database setup ---
conn = sqlite3.connect("warnings.db")
c = conn.cursor()
c.execute("""
CREATE TABLE IF NOT EXISTS warnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    guild_id INTEGER,
    reason TEXT,
    moderator_id INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# --- Commands ---

@bot.command(name="warn")
@commands.has_permissions(manage_messages=True)
async def warn(ctx, member: discord.Member, *, reason="No reason provided"):
    c.execute("INSERT INTO warnings (user_id, guild_id, reason, moderator_id) VALUES (?, ?, ?, ?)",
              (member.id, ctx.guild.id, reason, ctx.author.id))
    conn.commit()
    await ctx.send(f"⚠️ {member.mention} has been warned. Reason: {reason}")

@bot.command(name="warnings")
@commands.has_permissions(manage_messages=True)
async def warnings(ctx, member: discord.Member):
    c.execute("SELECT reason, timestamp, moderator_id FROM warnings WHERE user_id=? AND guild_id=?",
              (member.id, ctx.guild.id))
    rows = c.fetchall()

    if not rows:
        await ctx.send(f"✅ {member.mention} has no warnings.")
        return

    embed = discord.Embed(title=f"Warnings for {member}", color=discord.Color.orange())
    for idx, (reason, timestamp, moderator_id) in enumerate(rows, start=1):
        moderator = ctx.guild.get_member(moderator_id)
        mod_name = moderator.name if moderator else "Unknown"
        embed.add_field(name=f"#{idx} • {timestamp}", value=f"Reason: {reason}\nModerator: {mod_name}", inline=False)

    await ctx.send(embed=embed)

@bot.command(name="clearwarnings")
@commands.has_permissions(administrator=True)
async def clearwarnings(ctx, member: discord.Member):
    c.execute("DELETE FROM warnings WHERE user_id=? AND guild_id=?", (member.id, ctx.guild.id))
    conn.commit()
    await ctx.send(f"🧹 Cleared all warnings for {member.mention}")



# Unified runner
async def main():
    bot_task = asyncio.create_task(bot.start(str(bot_token)))
    app_task = asyncio.create_task(app.run_task(host="0.0.0.0", port=5000))
    meme = asyncio.create_task(auto_meme())
    await asyncio.gather(bot_task, app_task, meme)

if __name__ == '__main__':
    asyncio.run(main())