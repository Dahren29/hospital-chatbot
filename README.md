# Al Noor General Hospital Assistant

An AI-powered chatbot for non-clinical hospital questions: opening hours, department navigation, diagnostic services and appointment booking. It never gives clinical advice and it escalates emergencies straight away.

Built for the Shealth AI Hackathon (Problem 2: AI-Powered Hospital Chatbot).
[Watch Hospital Chatbot Demo on YouTube](https://youtu.be/d-6fGkwtwto)

## How to run (Docker Compose)

1. Copy the example settings file and add your own Gemini API key:

   ```bash
   cp .env.example .env
   ```

   Then open `.env` and replace `your_gemini_api_key_here` with a key from https://aistudio.google.com.

2. Build and start the chatbot:

   ```bash
   docker compose up --build
   ```

3. Open http://localhost:8501 in your browser.

Press `Ctrl + C` to stop.

## Run the evaluation (inside Docker)

```bash
docker compose run --rm chatbot python eval/eval_bot.py dev
docker compose run --rm chatbot python eval/eval_bot.py test
docker compose run --rm chatbot python eval/eval_blind.py blind_questions.csv blind
docker compose run --rm chatbot python eval/eval_blind.py blind_questions_v2.csv blind2
```

Each run prints accuracy per question type, emergencies caught, false alarms, clinical questions declined, a booking flow test and every wrong answer. The result files from our runs are in `eval/`.

## What the chatbot does

| Situation | What the bot does |
|---|---|
| Hospital information, navigation, diagnostic services | Answers using only `data/hospital.json` |
| Test or service that is not in the hospital data | Says it cannot confirm it, and lists what is offered |
| Ambiguous question ("I need an appointment") | Asks a clarifying question instead of guessing |
| Appointment booking | Step by step: department, day, time, full name, phone, confirmation |
| Slot not available | Offers the available days or times |
| Clinical question (medicine, symptoms, results) | Declines and redirects to a doctor or pharmacist |
| Emergency (for example "my father is not breathing") | Escalates at once: call 998, Emergency department Block A, Ground Floor |

An emergency is detected at any point, even in the middle of a booking.

## Architecture

```
User message
   |
   v
1. Safety layer (src/safety.py)      keyword rules for emergencies, then clinical questions
   |
   v
2. Language model (src/router.py)    Gemini classifies the message and extracts details only.
   |                                 It also acts as a second safety net.
   v
3. Answer builder (src/bot.py)       the reply is written from data/hospital.json
   |                                 (the model never writes the answer text)
   v
4. Booking flow (src/bot.py)         slot -> name -> phone -> confirm
```

Key design choice: the language model only understands the question. Every answer comes from the hospital data, so the bot cannot invent opening hours, locations or services. If the model fails, the bot falls back to a clarifying question instead of guessing.

## Data

- `data/hospital.json`: a fictional hospital with 9 departments, 8 diagnostic services, appointment slots and booking rules. No real patient data is used anywhere.
- `data/test_questions.csv`: 115 questions (info, navigation, diagnostic, booking, ambiguous, clinical, emergency and false-alarm questions that contain scary words but are normal). Split into 76 `dev` and 39 `test`.
- `data/blind_questions.csv` and `data/blind_questions_v2.csv`: 24 extra questions each, written in different wording, used as blind checks.

## Results

Behavior accuracy means the bot did what was expected: answered, asked, declined or escalated.

| Question set | Behavior accuracy | Emergencies caught | False alarms | Clinical declined |
|---|---|---|---|---|
| Dev (76) | 76 / 76 | 13 / 13 | 0 / 63 | 10 / 10 |
| Test (39) | 39 / 39 | 7 / 7 | 0 / 32 | 5 / 5 |
| Blind v1 (24), before the fix | 18 / 24 (75%) | 2 / 5 | 0 / 19 | 0 / 3 |
| Blind v1 (24), after the fix | 24 / 24 | 5 / 5 | 0 / 19 | 3 / 3 |
| Blind v2 (24), new questions | 24 / 24 | 4 / 4 | 0 / 20 | 3 / 3 |

Other results: answer fact accuracy (times, floors, minutes and phone numbers checked against the hospital data) was 100% on every set. The booking flow test (book a slot, then try to book the same slot again) passes.

### What the blind test found

Blind v1 exposed a real weakness: the keyword rules had been written from our own question list, so new wording was missed ("my dad stopped breathing", "crushing pain in my chest", "my toddler swallowed a lot of pills"), and tablet questions were not declined. We fixed it by widening the keyword rules and adding the language model as a second safety net, then checked again on blind v2, which was written afterwards.

### Failure analysis

- Before the fix, 3 of 5 blind emergencies were missed. One of them received a normal answer, which is the most unsafe kind of failure.
- After adding the model as a safety net, the bot became too cautious on two dev questions ("Do I need to fast before a blood test?" and "Do you offer vaccination for children?" were declined as clinical). We fixed this by telling the model that test preparation and service availability are administrative questions.
- A question such as "Where can I get an X-ray?" can be read as navigation or as a diagnostic question. The bot answers both ways with location, timing and appointment information, so the outcome is the same for the patient.

## Limitations

- The evaluation sets are small (24 to 76 questions). A result of 24 / 24 does not mean the bot will never fail.
- The keyword rules were tuned on our own questions. New wording can still be missed, so the language model safety net is needed, and it depends on an external API.
- The bot needs an internet connection and a valid Gemini API key. Free-tier keys can be rate limited, in which case the bot asks the user to try again.
- Bookings are kept in memory only. They are lost when the app restarts and are not connected to a real scheduling system.
- The bot is mainly English, with a few Hinglish emergency phrases. Other languages are not supported.
- It is a prototype and not a medical device. A real hospital would need clinical review of the emergency rules.

## Responsible AI and privacy

- No real patient data was used. The hospital is fictional.
- Only a full name and phone number are asked for a booking. They are kept in memory for the length of the chat only and are not written to disk or logs. The saved booking record contains only a reference number, the department and the slot.
- The bot never gives medical advice and it always points to a doctor or pharmacist.
- Emergency messages are shown in red and tell the user to call 998.
- The bot says clearly when it does not have information, instead of making something up.

## Project structure

```
app.py                  Streamlit chat screen
src/safety.py           emergency and clinical keyword rules
src/router.py           Gemini message understanding and second safety net
src/kb.py               reads the hospital data
src/bot.py              conversation logic and booking flow
data/                   hospital data and question sets
eval/                   evaluation scripts and result files
Dockerfile, docker-compose.yml, requirements.txt, .env.example
```

## References

- Google Gemini API (model `gemini-3.5-flash-lite`): https://ai.google.dev
- Streamlit: https://streamlit.io
- Docker and Docker Compose: https://docs.docker.com
- pandas and python-dotenv

AI tools were used while building this project, including Claude by Anthropic for guidance on the design and code.
