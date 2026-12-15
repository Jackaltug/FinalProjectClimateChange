import os  # Used to delete temporary image files after prediction
import asyncio  # Used to run the model in a background thread without blocking the bot
import random
import discord
from discord.ext import commands
from model import predict_waste  # Imports waste prediction, bin destination, and random fact logic

# NOT 2: mesajları okuyabilmesi için ve '!' ile başlatılabilmesi için kod yaz (Bitti)

intents = discord.Intents.default()
intents.message_content = True
# Disables default help so the custom !help command works without conflict
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)


QUESTIONS = [

    {
        "question": "Which gas traps heat in the atmosphere on Earth?",
        "options": ["A) Noble Gases", "B) GreenHouse gases", "C) Inert gases", "D) Halogens" ],
        "answer": "B",
        "information": "Carbon dioxide (CO₂), methane (CH₄), and nitrous oxide are the primary greenhouse gases which trap heat on Earth."
    },

    {
        "question": "What happens to ocean water as it absorbs excess carbon dioxide (CO₂) from the atmosphere?",
        "options": ["A) It becomes more alkaline", "B) It undergoes ocean acidification", "C) Its salinity drops to zero", "D) It stops circulating completely"],
        "answer": "B",
        "information": "CO₂ reacts with seawater to form carbonic acid, lowering the ocean's pH and harming coral reefs and shellfish."
    },

    {
        "question": "How does large-scale deforestation accelerate climate change?",
        "options": ["A) Trees release nitrogen gas when cut", "B) Fewer trees are available to absorb CO₂ and stored carbon is released", "C) Forests block sunlight from warming the ground", "D) Cutting trees increases cloud formation"],
        "answer": "B",
        "information": "Forests act as major carbon sinks; clearing or burning them releases stored carbon back into the atmosphere. That's why trees are important for our Earth's life."
    },

    {
        "question": "What is the albedo effect in the context of melting Arctic sea ice?",
        "options": ["A) Dark ocean water absorbs more solar heat than bright white ice", "B) Melting ice cools the surrounding ocean currents", "C) Ice reflects less sunlight as it thickens", "D) Clouds trap cold air over the poles"],
        "answer": "A",
        "information": "White ice reflects most sunlight, whereas darker exposed ocean water absorbs heat, creating a warming feedback loop."
    },

    {
        "question": "Which greenhouse gas is released in large amounts from livestock farming, rice paddies, and landfills?",
        "options": ["A) Ozone (O₃)", "B) Methane (CH₄)", "C) Argon (Ar)", "D) Sulfur dioxide (SO₂)"],
        "answer": "B",
        "information": "Methane traps far more heat per molecule than CO₂ over a 20-year period, making it a potent short-lived climate pollutant."
    },

    {
        "question": "What is 'permafrost', and why does its thawing concern climate scientists?",
        "options": ["A) Deep ocean ice that raises tides when melted", "B) Permanently frozen ground that releases trapped methane and CO₂ as it thaws", "C) High-altitude snow that reflects UV rays", "D) Glacial freshwater lakes in mountain ranges"],
        "answer": "B",
        "information": "Arctic permafrost holds vast amounts of ancient organic carbon that decomposes into greenhouse gases when thawed."
    },

    {
        "question": "Which of the following best defines a 'carbon sink'?",
        "options": ["A) A factory that produces fossil fuels", "B) A natural or artificial reservoir that absorbs more carbon than it releases", "C) A tax placed on industrial emissions", "D) A device that measures air pollution"],
        "answer": "B",
        "information": "Oceans, forests, and healthy soils are major natural carbon sinks that help regulate atmospheric CO₂ levels."
    },

    {
        "question": "Why are coral reefs experiencing widespread 'bleaching' events?",
        "options": ["A) Overfishing removes all algae", "B) Warmer ocean temperatures cause corals to expel their symbiotic algae", "C) Increased moonlight penetrates deeper water", "D) Ocean currents carry excess sand onto reefs"],
        "answer": "B",
        "information": "When water stays too warm, corals expel the colorful algae living in their tissues, turning white and becoming vulnerable to starvation."
    },

    {
        "question": "What is the main difference between climate 'mitigation' and climate 'adaptation'?",
        "options": ["A) Mitigation reduces emissions; adaptation adjusts to the impacts of climate change", "B) Mitigation is for cities; adaptation is only for oceans", "C) Mitigation focuses on weather forecasts; adaptation stops volcanic eruptions", "D) There is no difference between the two terms"],
        "answer": "A",
        "information": "Switching to solar power is mitigation, while building seawalls or planting drought-resistant crops is adaptation."
    },

    {
        "question": "Which sector is the single largest contributor to global greenhouse gas emissions?",
        "options": ["A) Waste management", "B) Energy production (electricity and heat)", "C) Aviation alone", "D) Textile manufacturing"],
        "answer": "B",
        "information": "Burning coal, oil, and natural gas to generate electricity and heat accounts for the largest share of global emissions."
    },

    {
        "question": "How do electric vehicles (EVs) help reduce climate change compared to gasoline cars?",
        "options": ["A) They produce zero tailpipe exhaust emissions", "B) They cool the air around the road", "C) They never need electricity", "D) They remove CO2 from clouds while driving"],
        "answer": "A",
        "information": "Electric vehicles have no tailpipe emissions, and when charged with clean energy like wind or solar, their overall climate impact is much lower."
    },

    {
        "question": "What does 'renewable energy' mean?",
        "options": ["A) Energy from sources that naturally replenish quickly", "B) Energy that only comes from coal mines", "C) Energy that cannot be stored or moved", "D) Energy created by burning plastic"],
        "answer": "A",
        "information": "Solar, wind, hydro, and geothermal energy renew naturally and produce far fewer greenhouse gases than fossil fuels."
    },

    {
        "question": "Why are wildfires becoming more frequent or intense in many dry regions?",
        "options": ["A) Higher temperatures and longer droughts dry out plants and soil", "B) Rain makes dry wood burn faster", "C) Wind stops blowing during hot weather", "D) Cold ocean water heats up forests"],
        "answer": "A",
        "information": "Warmer temperatures dry out vegetation more quickly, turning forests and grasslands into easier fuel when a spark starts."
    },

    {
        "question": "What is a 'fossil fuel'?",
        "options": ["A) A fuel formed over millions of years from ancient organic matter", "B) A battery made from plant leaves", "C) Fuel produced only by wind turbines", "D) Water vapor trapped in clouds"],
        "answer": "A",
        "information": "Coal, oil, and natural gas formed from ancient organisms and release stored carbon into the atmosphere when burned."
    },

    {
        "question": "How does melting land ice (such as glaciers and ice sheets) affect coastlines?",
        "options": ["A) It adds water to the ocean and raises sea levels", "B) It lowers sea levels everywhere", "C) It turns ocean water into fresh lakes", "D) It stops tides from happening"],
        "answer": "A",
        "information": "Water that was stored on land in glaciers and ice sheets flows into the oceans, contributing to sea-level rise."
    },

    {
        "question": "Which daily habit can help lower a person's food-related carbon footprint?",
        "options": ["A) Reducing food waste and eating more plant-based meals", "B) Throwing away extra food every day", "C) Buying out-of-season foods flown long distances only", "D) Boiling extra water and pouring it out"],
        "answer": "A",
        "information": "Wasted food wastes the energy, water, and land used to grow it, and decomposing food in landfills releases methane."
    },

    {
        "question": "What is the 'greenhouse effect' in simple terms?",
        "options": ["A) Certain gases trap some of the heat radiating from Earth's surface", "B) Glass roofs are built over farmland", "C) Sunlight is blocked from reaching Earth", "D) Oxygen turns into carbon dioxide at night"],
        "answer": "A",
        "information": "A natural greenhouse effect keeps Earth warm enough for life, but extra greenhouse gases trap too much heat and warm the planet."
    },

    {
        "question": "Why do extreme heatwaves pose a serious risk to people and cities?",
        "options": ["A) High heat can cause heat illness and strain power grids", "B) Extreme heat makes all buildings shrink", "C) Heatwaves freeze water pipes in summer", "D) Cities cannot use fans or shade during heat"],
        "answer": "A",
        "information": "Long heatwaves can lead to heat exhaustion or heat stroke, especially for vulnerable groups, while heavy air conditioning strains electricity grids."
    },

    {
        "question": "How do wetlands and coastal mangroves help with climate change?",
        "options": ["A) They store carbon and buffer coasts against storms and waves", "B) They turn salt water into oil", "C) They block all wind across continents", "D) They stop plants from growing nearby"],
        "answer": "A",
        "information": "Mangroves, marshes, and wetlands trap large amounts of carbon in their soil and protect shorelines from erosion and storm surges."
    },

    {
        "question": "What does 'net zero' emissions generally mean?",
        "options": ["A) Cutting emissions as much as possible and balancing any remaining ones", "B) Stopping all human breathing", "C) Never using electricity again", "D) Deleting all weather data"],
        "answer": "A",
        "information": "Net zero means sharply reducing greenhouse gas emissions and offsetting remaining emissions through removals like forest restoration."
    }

]

best_scores = {}  # Stores each user's highest score keyed by user_id so scores are not lost
active_players = set()  # Stores user_ids of players who currently have an active round in progress


@bot.command()
async def question(ctx):
    user_id = ctx.author.id  # Gets the unique Discord ID of the player who ran the command

    if user_id in active_players:  # Prevents a user from starting a second round at once so questions and rounds do not mix up
        await ctx.send("You already have an active round in progress!")
        return  # Sends the warning message and exits the function early so a duplicate round does not start

    active_players.add(user_id)  # Marks the player as currently playing so they cannot start another round

    try:  # Ensures cleanup runs at the end even if an unexpected error occurs
        score = 0  # Starts the current round score at zero
        level = 1  # Starts the player at Level 1
        valid_options = ["A", "B", "C", "D"]  # List of all accepted valid option letters
        selected_questions = random.sample(QUESTIONS, 5)  # Picks 5 unique random questions to prevent repeats

        for question_no, selected_question in enumerate(selected_questions, start=1):  # Numbers the 5 selected questions from 1 to 5
            time_limit = max(10, 35 - (level * 5))  # Decreases time by 5s as level rises, capped at 10 seconds

            await ctx.send(f"Level {level} ({time_limit}s) | Question {question_no}/5: {selected_question['question']}")  # Sends the level, timer, question number, and question text
            for option in selected_question["options"]:  # Sends each option (A, B, C, D) as a separate message
                await ctx.send(option)

            def check(msg):  # Verifies that the reply comes from the same user in the same channel
                return msg.author == ctx.author and msg.channel == ctx.channel

            try:  # Waits for the player's answer within the allowed time limit
                reply = await bot.wait_for("message", timeout=time_limit, check=check)
            except TimeoutError:  # Runs when time runs out
                await ctx.send(f"Time is up! The answer was {selected_question['answer']}.")
                await ctx.send(selected_question["information"])  # Shares the educational note after time runs out
                continue  # Moves directly to the next question

            user_answer = reply.content.strip().upper()  # Removes leading/trailing spaces and converts lowercase to uppercase, preventing false wrong answers from typing differences

            if user_answer not in valid_options:  # Checks whether the input is A, B, C, or D; warns and shows the right answer if invalid
                await ctx.send(f"Invalid option! Please type A, B, C, or D. The answer was {selected_question['answer']}.")
                await ctx.send(selected_question["information"])  # Still shows the climate info even if invalid, since the info matters
                continue  # Moves to the next question without awarding points

            if user_answer == selected_question["answer"]:  # Checks if the chosen letter matches the correct answer; if so:
                score += 10  # Adds 10 points for a correct answer
                level += 1  # Increases the level by 1 for the next question
                await ctx.send(f"Correct! Level up! Current level: {level} | Score: {score}")  # Shows the current level and score
            else:  # Runs when the choice is between A and D but is incorrect
                await ctx.send(f"Not quite the answer! The answer was {selected_question['answer']}. Current level: {level} | Score: {score}")

            await ctx.send(selected_question["information"])  # Sends the explanation text for the answered question

        old_best = best_scores.get(user_id, 0)  # Gets the player's previous best score, or 0 if they have none

        if score > old_best:  # Checks if this round's score beats the previous record
            best_scores[user_id] = score  # Saves the new personal best score if it beat the old record
            await ctx.send(f"Round finished! Final score: {score} | Reached Level: {level}. New personal best!")
        else:  # Keeps the old record when the new score is equal or lower
            await ctx.send(f"Round finished! Final score: {score} | Reached Level: {level}. Personal best: {best_scores[user_id]}")
    finally:  # Always runs whether the round finishes normally or exits with an error
        active_players.discard(user_id)  # Removes the player from the set so they can start another round, preventing lockups


@bot.command()
async def best(ctx):
    user_id = ctx.author.id  # Gets the ID of the user checking their personal best

    if user_id in best_scores:  # Checks if the user has a saved record
        user_best = best_scores[user_id]
        await ctx.send(f"Your personal best score is: {user_best}")
    else:  # Runs for users who have not completed a round yet
        await ctx.send("You have not played yet. Because of that, your score is 0. Type !question to start learning while playing!")


@bot.command(name="scan")  # Scans an attached waste image and returns class, bin, and a random fact
async def scan(ctx):
    if not ctx.message.attachments:  # Stops if the user ran !scan without attaching a file
        await ctx.send("Please attach a waste photo with `!scan` (e.g., type `!scan` and upload an image).")
        return

    attachment = ctx.message.attachments[0]  # Takes the first uploaded attachment
    if not attachment.filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):  # Checks allowed image extensions
        await ctx.send("Please send a valid image file (`.png`, `.jpg`, `.jpeg`, or `.webp`).")
        return

    temp_path = f"temp_{ctx.author.id}_{attachment.filename}"  # Unique temporary file path per user
    await attachment.save(temp_path)  # Downloads the image locally for model prediction

    try:
        # Runs prediction in a separate thread so the bot stays responsive
        result = await asyncio.to_thread(predict_waste, temp_path)
        confidence_pct = result["confidence"] * 100  # Converts 0-1 probability into percentage

        message = (
            f"**Detected Waste:** {result['waste_type']} ({confidence_pct:.1f}% confidence)\n"
            f"**Where It Goes:** {result['destination']}\n"
            f"**Did You Know?** {result['fact']}"
        )
        await ctx.send(message)  # Sends the result with standard Discord line breaks (\n)
    finally:
        if os.path.exists(temp_path):  # Deletes the temporary file even if an error happens
            os.remove(temp_path)


# "\n" Used to separate lines
@bot.command()
async def help(ctx):
    help_message = (
        "**Climate & Waste Bot — Commands & Rules**\n"
        "• `!question` — Start a 5-question round on climate change. Answer with **A, B, C, or D**.\n"
        "• `!best` — Check your personal highest score.\n"
        # Lists the new waste-scanning command in help
        "• `!scan` — Upload a waste photo with this command to identify the material, see where it goes, and get a random recycling fact.\n"
        "• `!help` — Show this command list.\n\n"
        "**How the Quiz Works**\n"
        "• Each correct answer gives **+10 points** and levels you up.\n"
        "• Time gets shorter as your level increases (minimum **10 seconds**).\n"
        "• Every question shares a short **information** note after you answer or time runs out."
    )
    await ctx.send(help_message)
 

#Bot token to start the bot (ofcourse)
bot.run("BOT_TOKEN")
