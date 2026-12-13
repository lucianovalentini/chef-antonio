import logging
import os
import uuid
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("chef_antonio")

MENU = {
    "Antipasti": [
        {"name": "Bruschetta al Pomodoro", "description": "Pane tostato, pomodoro fresco e basilico", "price": 7.50},
        {"name": "Caprese", "description": "Mozzarella, pomodoro e basilico", "price": 9.00},
        {"name": "Arancini", "description": "Polpette di riso siciliane, 3 pezzi", "price": 8.50},
    ],
    "Pasta": [
        {"name": "Spaghetti alla Carbonara", "description": "Guanciale, uovo, pecorino e pepe", "price": 14.00},
        {"name": "Tagliatelle al Ragù", "description": "Pasta fresca con ragù della casa", "price": 15.50},
        {"name": "Penne all'Arrabbiata", "description": "Pomodoro, aglio e peperoncino", "price": 12.50},
        {"name": "Ravioli Ricotta e Spinaci", "description": "Ravioli fatti a mano con burro e salvia", "price": 16.00},
    ],
    "Pizza": [
        {"name": "Margherita", "description": "Pomodoro, mozzarella e basilico", "price": 12.00},
        {"name": "Diavola", "description": "Pomodoro, mozzarella e salame piccante", "price": 14.50},
        {"name": "Quattro Formaggi", "description": "Mozzarella, gorgonzola, fontina e parmigiano", "price": 15.00},
        {"name": "Prosciutto e Funghi", "description": "Pomodoro, mozzarella, prosciutto e funghi", "price": 15.50},
    ],
    "Dolci": [
        {"name": "Tiramisù", "description": "Mascarpone, caffè e cacao", "price": 7.00},
        {"name": "Panna Cotta", "description": "Panna cotta alla vaniglia con frutti di bosco", "price": 6.50},
        {"name": "Cannoli Siciliani", "description": "Cannoli ripieni di ricotta, 2 pezzi", "price": 7.50},
    ],
    "Bevande": [
        {"name": "Acqua Naturale", "description": "Acqua naturale, 500 ml", "price": 2.00},
        {"name": "Acqua Frizzante", "description": "Acqua frizzante, 500 ml", "price": 2.00},
        {"name": "Limonata della Casa", "description": "Limonata fresca fatta in casa", "price": 4.00},
        {"name": "Espresso", "description": "Espresso italiano", "price": 2.50},
    ],
}

ITEMS = {
    item["name"]: {"category": category, **item}
    for category, category_items in MENU.items()
    for item in category_items
}


def menu_embed(category: str) -> discord.Embed:
    embed = discord.Embed(
        title=f"🍝 Chef Antonio — {category}",
        description="Scegli una categoria qui sotto per sfogliare il menu.",
        color=discord.Color.from_rgb(183, 54, 45),
    )
    for item in MENU[category]:
        embed.add_field(
            name=f'{item["name"]} · €{item["price"]:.2f}',
            value=item["description"],
            inline=False,
        )
    embed.set_footer(text="Buon appetito!")
    return embed


class MenuCategoryButton(discord.ui.Button):
    def __init__(self, category: str):
        super().__init__(
            label=category,
            style=discord.ButtonStyle.primary,
            custom_id=f"menu:{category.lower()}",
        )
        self.category = category

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, MenuView):
            await interaction.response.edit_message(
                embed=menu_embed(self.category),
                view=view,
            )


class MenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        for category in MENU:
            self.add_item(MenuCategoryButton(category))


class OrderView(discord.ui.View):
    def __init__(self, bot: "ChefAntonioBot", customer_id: int):
        super().__init__(timeout=180)
        self.bot = bot
        self.customer_id = customer_id
        self.selected_item: str | None = None
        self.quantity = 1

        item_options = [
            discord.SelectOption(
                label=name,
                value=name,
                description=f'{details["category"]} · €{details["price"]:.2f}',
            )
            for name, details in ITEMS.items()
        ]
        self.add_item(ItemSelect(item_options))
        self.add_item(QuantitySelect())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.customer_id:
            await interaction.response.send_message(
                "Questo menu d'ordine appartiene a un altro cliente.",
                ephemeral=True,
            )
            return False
        return True

    def summary(self) -> str:
        item = self.selected_item or "Seleziona un piatto"
        return f"**Piatto:** {item}\n**Quantità:** {self.quantity}\nConferma quando sei pronto."

    async def submit_order(self, interaction: discord.Interaction) -> None:
        if self.selected_item is None:
            await interaction.response.send_message(
                "Seleziona un piatto prima di inviare l'ordine.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await self.bot.deliver_order(
            interaction=interaction,
            item_name=self.selected_item,
            quantity=self.quantity,
        )
        await interaction.followup.send(result, ephemeral=True)
        self.stop()


class ItemSelect(discord.ui.Select):
    def __init__(self, options: list[discord.SelectOption]):
        super().__init__(
            placeholder="Scegli un piatto",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, OrderView):
            view.selected_item = self.values[0]
            await interaction.response.edit_message(content=view.summary(), view=view)


class QuantitySelect(discord.ui.Select):
    def __init__(self):
        super().__init__(
            placeholder="Scegli la quantità",
            min_values=1,
            max_values=1,
            options=[
                discord.SelectOption(label=str(quantity), value=str(quantity), default=quantity == 1)
                for quantity in range(1, 11)
            ],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, OrderView):
            view.quantity = int(self.values[0])
            await interaction.response.edit_message(content=view.summary(), view=view)


class SubmitOrderButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="Invia ordine", style=discord.ButtonStyle.success)

    async def callback(self, interaction: discord.Interaction) -> None:
        view = self.view
        if isinstance(view, OrderView):
            await view.submit_order(interaction)


class ChefAntonioBot(commands.Bot):
    async def setup_hook(self) -> None:
        synced = await self.tree.sync()
        logger.info("Synced %d application command(s)", len(synced))

    async def deliver_order(
        self,
        interaction: discord.Interaction,
        item_name: str,
        quantity: int,
    ) -> str:
        channel_id_value = os.getenv("KITCHEN_CHANNEL_ID", "").strip()
        try:
            channel_id = int(channel_id_value)
        except ValueError:
            logger.error("KITCHEN_CHANNEL_ID is missing or is not a valid integer")
            return "La cucina non è configurata. Avvisa il personale e riprova più tardi."

        channel = self.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.fetch_channel(channel_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                logger.exception("Could not access configured kitchen channel")
                return "Non è stato possibile raggiungere la cucina. Riprova più tardi."

        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            logger.error("KITCHEN_CHANNEL_ID does not identify a text channel or thread")
            return "La cucina non è configurata correttamente. Avvisa il personale."

        item = ITEMS[item_name]
        total = item["price"] * quantity
        order_id = uuid.uuid4().hex[:8].upper()
        customer_name = interaction.user.display_name
        embed = discord.Embed(
            title=f"Nuovo ordine · #{order_id}",
            color=discord.Color.gold(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(name="Cliente", value=customer_name, inline=True)
        embed.add_field(name="Piatto", value=item_name, inline=True)
        embed.add_field(name="Categoria", value=item["category"], inline=True)
        embed.add_field(name="Quantità", value=str(quantity), inline=True)
        embed.add_field(name="Prezzo unitario", value=f'€{item["price"]:.2f}', inline=True)
        embed.add_field(name="Totale", value=f"€{total:.2f}", inline=True)
        try:
            await channel.send(
                embed=embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Failed to deliver order %s to the kitchen", order_id)
            return "La cucina non ha potuto ricevere l'ordine. Riprova o contatta il personale."

        return (
            f"Grazie, {customer_name}! Il tuo ordine **#{order_id}** è stato inviato "
            f"alla cucina: **{quantity} × {item_name}** — **€{total:.2f}**."
        )


bot = ChefAntonioBot(command_prefix="!", intents=discord.Intents.default())


@bot.tree.command(name="menu", description="Sfoglia il menu italiano di Chef Antonio")
async def menu_command(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(
        embed=menu_embed("Antipasti"),
        view=MenuView(),
    )


@bot.tree.command(name="order", description="Prepara un ordine per la cucina")
async def order_command(interaction: discord.Interaction) -> None:
    view = OrderView(bot, interaction.user.id)
    view.add_item(SubmitOrderButton())
    await interaction.response.send_message(
        content=view.summary(),
        view=view,
        ephemeral=True,
    )


def main() -> None:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Set the DISCORD_TOKEN environment variable before starting the bot.")
    bot.run(token)


if __name__ == "__main__":
    main()
