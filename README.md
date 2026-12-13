# Chef Antonio

*Official Valentini bot*

A small Italian restaurant ordering bot for Discord, built with Python and `discord.py`. It provides a browsable Italian menu, interactive item and quantity selection, private kitchen-channel order delivery, and an ephemeral confirmation for the customer.

## Requirements

- Python 3.10 or newer
- A Discord application and bot
- A private Discord text channel for kitchen orders

## Discord setup

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications), add a bot, and copy its token. Keep the token private.
2. Invite the bot to your server with the `bot` and `applications.commands` scopes. Grant it permission to view and send messages in the kitchen channel, and to embed links.
3. Create a private text channel for the kitchen and restrict access to the kitchen staff and the bot. Copy its channel ID (enable Developer Mode in Discord, then right-click the channel and choose **Copy Channel ID**).

## Configure and run

From this directory, install the dependency:

```bash
python -m pip install -r requirements.txt
```

Set these environment variables in your shell. Do not commit the bot token or put it in a shared file:

```bash
export DISCORD_TOKEN="your-bot-token"
export KITCHEN_CHANNEL_ID="your-private-channel-id"
python bot.py
```

On startup, the bot registers the `/menu` and `/order` application commands. Registration can take a short time to appear in Discord.

## Using the bot

- `/menu` displays the Italian menu. Use the category buttons to browse antipasti, pasta, pizza, desserts, and drinks.
- `/order` opens a private order form. Select a menu item and quantity (1–10), then choose **Invia ordine**.
- The order is posted only to the configured kitchen channel. The customer receives an ephemeral confirmation with the order number and total.

The kitchen channel should be private and accessible only to the intended kitchen staff and the bot. The bot uses the channel ID you configure; it does not change Discord channel permissions.

## Automated checks

GitHub Actions runs on pushes and pull requests. It installs the bot dependencies, checks `bot.py` with Ruff, and compiles it on Python 3.10 and 3.12. These checks do not start the bot and do not require a Discord token.
