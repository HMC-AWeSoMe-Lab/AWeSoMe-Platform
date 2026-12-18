# An Open-Source Platform for Studying Conversational Interventions

## Our Mission

Designing a website tool from scratch requires valuable time, which could be spent conducting research. To lower the technical barrier, our adapter interface allows researchers to add their own conversations and interventions to our platform without touching the code that sets up the website, such as the HTML files of the pages. The platform has all the required features already completed, such as general interventions that can be customized, a user interface where participants can interact with conversations, and data collection to store participants' actions during the study locally.

![Chat Page](docs/chat.svg)

---

This platform was designed for researchers interested in studying conversational interventions. It has an abstract interface, which decreases the coding burden for researchers (more information in [**Adapter and Interface**](#adapter-and-interface)). Our website also supports three popular general interventions: a pop-up box, highlighting, and a feedback box, which can be easily implemented to fit most research needs. Any additional interventions can be added by the researcher (more information in [**Interventions**](#interventions)). All actions taken by participants during the study are recorded and stored through our data collection system, which can later be accessed by researchers (more information in [**Data Collection**](#data-collection)).

---

## How to Start

To try the platform before designing your own study, run it with the built-in demo conversation (`DemoAdapter`, set in `config.py`). We recommend doing the following in a fresh virtural envirnment:

```bash
pip install flask markdown pytz 
python backend/database/init_db.py   # creates the database; type "yes" when asked
python app.py
```

Then open `http://127.0.0.1:5001` in your browser. `convokit` is only needed if you use the ConvoKit adapter (`pip install convokit`).

To set up your own study:

1. Write an adapter for your conversations in `backend/adapters`, then tell the platform to use it by changing a few lines in `config.py`. No other code needs to change.

   * To learn more about this, see the [**Adapter and Interface**](#adapter-and-interface) section.

2. Choose and customize your interventions in the `INTERVENTIONS` list in `app.py`, or write your own.

   * To see how to do this, see the [**Interventions**](#interventions) section.

3. Finally, customize the pages and features of your study using:

   * [**Platform Structure**](#platform-structure)
   * [**Surveys and Additional Pages**](#surveys-and-additional-pages)
   * [**Data Collection**](#data-collection)
   * [**Settings Configuration**](#settings-configuration)

---

## Required Technical Skills

Researchers need to be comfortable writing Python: adapters are Python classes, and interventions are set up and customized through parameters in Python. The built-in interventions can be customized without touching HTML or CSS. Small amounts of HTML and CSS are only needed to create an entirely new type of intervention or to change how one looks. Additionally, to add custom information to the welcome, instruction, or exit pages, researchers will need to edit the HTML files in the templates folder. More information about this can be found in the [**Surveys and Additional Pages**](#surveys-and-additional-pages) and the [**Interventions**](#interventions). 


---
<a id="platform-structure"></a>
## Platform Structure

The platform consists of one main chat page and three optional pages: the welcome page, instructions page, and ending page. Participants see them in that order: the welcome page, which introduces the study, asks for consent, and can contain an entry questionnaire; the instructions page, which can optionally show a short summary of the conversation; the chat page; and the ending page, which thanks participants and can contain an exit questionnaire. Each page can be switched on or off. 

➡️ **Read more:** [Platform Structure](docs/platform-structure.md)

<a id="adapter-and-interface"></a>

## Adapter and Interface

The Adapter and Interface framework allows researchers to connect any type of conversation dataset to the platform without modifying the website itself. By implementing a small number of required interface functions, researchers can use ConvoKit corpora, local files, databases, live APIs, or other custom conversation sources. Once the adapter is written, switching to it only takes a few lines in `config.py`.

➡️ **Read more:** [**Adapter and Interface**](docs/adapter-and-interface.md)

---

<a id="interventions"></a>

## Interventions

Our platform includes three built-in intervention types: popup boxes, highlighting, and feedback boxes. Researchers customize them through parameters (for example, the trigger event, the function that decides what to show, and display options) instead of editing the classes. For behavior that parameters cannot express, researchers can write their own subclass of one of these classes or of the abstract base intervention class.

➡️ **Read more:** [Interventions](docs/interventions.md)


---

<a id="surveys-and-additional-pages"></a>

## Surveys and Additional Pages

In addition to the conversation interface, the platform supports optional welcome, instructions, and exit pages. Researchers can customize these pages, edit questionnaires, and configure which pages are displayed throughout the study.

➡️ **Read more:** [Surveys and Additional Pages](docs/surveys-and-additional-pages.md)

---

<a id="data-collection"></a>

## Data Collection

The platform automatically records participant behavior throughout the study, including keystrokes, mouse events, button clicks, triggered interventions, questionnaire responses, and which condition (treatment or control) each participant was randomly assigned to. The data are stored in a local SQLite database and can be exported as CSV files for analysis.

➡️ **Read more:** [Data Collection](docs/data-collection.md)

---


<a id="settings-configuration"></a>

## Settings Configuration

Most aspects of the platform can be configured through the JSON settings file (`static/settings.json`). Researchers can switch the optional pages and questionnaires on or off, require a minimum comment length or reading time, decide whether participants can reply to any comment or only the last one, anonymize usernames, and change the look of the chat page, without modifying the source code.

➡️ **Read more:** [Settings Configuration](docs/settings-configuration.md)