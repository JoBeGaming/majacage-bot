# Majacage Bot for the Language Study Group Server

The Majacage Bot was developed by JoBe to serve the purpose of letting people with specific roles remove messages in a specified channel.

It is based on [pancake](https://github.com/JoBeGaming/pancake) and uses a fixed version of [discord.py-bot-mixins](https://github.com/JoBeGaming/discord.py-bot-mixins).

## Configuring

To configure the bot, change the settings in the [config.yaml](config.yaml) file.

```yaml
# Put the ID of your server here. This will be used to e.g. fetch roles for the
# bot.
server_id: ...
# When messages are deleted, the bot will log to this channel. Make sure the bot
# has the permissions to send messages here.
staff_log_channel_id: ...
# The channels (names are just the languages) are all in this category. Commands
# not added by src/cogs/teachers.py will still work in other channels.
practice_category_id: ...
# There is a given hierarchy of staff roles, with each one present on the server
# having it's ID be stored here. There can also be multiple role IDs per permission.
staff_roles:
  administrator:        ...
  junior_administrator: ...
  junior_moderator:     ...
  moderator:            ...
  helper:               ...
  junion_helper:        ...
  staff:                ...
languages:
  # IDs for the roles and channels are automatically searched when the bot is
  # first started. Only teacher role IDs are required.
  <teacher-role-id-1>: language-1
  <teacher-role-id-2>: language-2
  <teacher-role-id-3>: language-3
```

## Running the bot

Put your bot token in the [`.env`](.env) file in this folder. If no `.env` file exists, create one by copying [`.env.example`](.env.example).

Install all requirements using `pip`:

```shell
python -m pip install -r requirements.txt
```

Run the bot by setting your working directory to `/src`, then running `majacage.py`:

```shell
cd src
python majacage.py
```
