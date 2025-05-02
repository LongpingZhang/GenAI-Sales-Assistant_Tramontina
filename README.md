# 🛍️E‑commerce GenAI Assistant (RetailGPT+)

**RetailGPT+** is an retrieval‑augmented‑generation (RAG) chatbot framework for e‑commerce built on [RetailGPT](https://github.com/unicamp-dl/retailGPT). It combines

* a lightweight **NLP front end** powered by [Rasa](https://rasa.com/) for intent & entity recognition,  
* a **Large Language Model (LLM)** back end (default: GPT‑4o via the OpenAI API, or a local Llama 3 variant served by [Ollama](https://ollama.ai/)),  
* a **RAG toolset** for product search and recommendation,  
* persistent **cart & conversation storage** in Redis, and  
* a multi‑layer **Guardrail & Security** module for content filtering, credential hygiene, and rate‑limiting.  

The system acts as a virtual sales agent that can search a product catalogue, refine results, manage the user’s cart, and simulate checkout – all through natural conversation. Our ELEC 594 final report shows substantial gains in response accuracy, security, and flexibility compared with the vanilla RetailGPT baseline.

**Project Website**: [http://3.13.103.254](http://3.13.103.254). Check the [guide](./aws_deployment.md) for details of cloud deployment.

---

## Key Features

| Area | 🚀 Enhancements |
|------|--------------|
| Conversational NLP | Dual Intent & Entity Transformer (DIET) pipeline tuned with custom stories and rules |
| RAG Search | PandasAI‑driven code generation queries a cleaned, schema‑normalised product dataset |
| Cart Operations | Natural‑language add / remove / quantity‑change & session‑scoped persistence |
| Guardrails | Multilingual offensive‑content filter, AST‑based code‑threat detection, two‑tier rate‑limiting |
| Deployability | Choice of cloud LLM (OpenAI) or on‑prem Ollama for data‑private inference |

---

## ⚡Quick‑start (Linux)
The script in `run_retailgpt_plus.sh` spins up **Redis**, **Rasa core**, **Actions Server**, and the optional **Streamlit UI** in parallel. 

```
chmod +x run_retailgpt_plus.sh
```

**Note**: Before running the script, check `retailGPT/rasa_chatbot/endpoints.yml` and set endpoint to be `http://localhost:5055/webhook`.


## Maunual Installation

### Chat Interface

To install and run the chatbot demo interface, follow the steps below:

1. Clone the repository
2. Run `cd chat_interface` to go to the interface directory
3. [Install poetry](https://python-poetry.org/docs/#installing-with-the-official-installer) for dependency management
4. Install the dependencies with ```poetry install``` in your current active environment (using a separate python environment is advisable)
5. Go to the app's folder with ```cd src```
6. Run the interface application with ```streamlit run app.py```

The chatbot demo interface will be available at http://localhost:8501. You can interact with the chatbot by typing messages in the input box and pressing Enter.

### Rasa Chatbot

To install the dependencies and execute the chatbot:

1. Run `cd retailGPT/rasa_chatbot` to go to the Rasa chatbot directory
2. Run `poetry install` to install the dependencies in your current active environment (using a separate python environment is advisable)
3. Run `python -m spacy download en_core_web_lg` to download the [`spacy`](https://spacy.io/) model used
4. Run `rasa train` for training the model
5. Check `retailGPT/rasa_chatbot/endpoints.yml` and set endpoint to be `http://localhost:5055/webhook` for deployment without Docker.
6. Run `rasa run` if you want to run the application as an API.

Alternatively, instead of running `rasa run`, you can run `rasa shell` (can add `--debug` option to get more logs) for running the application and starting a chat directly in the terminal. This option can be useful if you don't want to run the separate interface application.

### Rasa's Actions Server

To install the dependencies and execute the actions server:

1. Run `cd retailGPT/actions_server` to go to the Rasa chatbot directory
2. Run `poetry install` to install the dependencies in your current active environment (using a separate python environment is advisable)
3. Make sure you have an environment variable `OPENAI_API_KEY` set with your API key value
   1. If you prefer using Open AI through Microsoft Azure, make sure you edit the boolean use_azure in llm_handler to True and set the following environment variables: 
       1. `AZURE_OPENAI_API_KEY`: key for azure Open AI
       2. `AZURE_RESOURCE`: Azure resource in which the model is deployed
       3. `AZURE_API_VERSION`: Api version of the deployment
4. Run `python -m rasa_sdk --actions actions` for running the server

### Database

The database is run as a Redis container. For running the database:

1. Make sure you have [Docker]() installed in your machine
2. Run `docker-compose up database`

The database will run at port 6379 and will be ready to use by the other applications

### Docker Database

You can also run everything through Docker using the compose file at the root of the project. Be aware that, in order for the containers to communicate between each other in the Docker network, you will also need to update the endpoints in the project. In this, sense, do:

In ```chat_interface/src/chatbot.py```: Change "localhost" to "rasa" in the Rasa chatbot URLs and "localhost" to "database" in the single Redis-related URL.

In ```retailGPT/rasa_chatbot/endpoints.tml```: Change "localhost" to "actions" 

In ```retailGPT/actions_server/src/LLMChatbot/services/chatbot.py```: Change "localhost" to "database"

## Code Architecture

If this is your first time working on this repository, you will probably need to get familiar with the files and directories listed below. Please note that not all the project's files are listed, only the most important ones.

- `chat_interface` : Interface application 
- `retailGPT` : Contains all the chatbot's logic
  - `rasa_chatbot` : [`Rasa`](https://rasa.com/) project
    - `endpoints.yml` : Contains the endpoints for the     bot, such as the action server and the tracker store.
    - `domain.yml` : Contains the domain of the bot, including intents, entities, actions, and responses.
    - `config.yml` : NLP pipeline used by Rasa
    - `data`
      - `nlu.yml` : Contains the NLU training data.
      - `stories.yml` : Contains the stories for the bot.
      - `rules.yml` : Contains the rules for the bot.
    - `models` : Contains the trained models for classifing intents and extracting slots.
  - `datasets` : fictional datasets that are used for testing and providing the available e-commerce products
  - `actions_server` : [`Rasa`](https://rasa.com/)'s custom actions server
    - `src`
      - `LLMChatbot`: implements the RAG-based subsystem
        - `chatbot.py` : Contains the code for the LLM-based chatbot.
        - `prompts.py` : Contains the prompts for the LLM-based chatbot.
        - `services`
            - `database.py` : Contains the code for the database service.
            - `product_handler.py` : Contains the code for product-related features.
            - `memory_handler.py` : Contains the code for memory-related features.
            - `cart_handler.py` : Contains the code for cart-related features.
            - `llm_handler.py` : Contains the code for LLM-related features
            - `guardrails` : Contains guardrails implementation

## Acknowledgments

We thank **Tramontina USA** for providing the product catalogue used in our experiments and the original **RetailGPT** authors for releasing their code under an open licence. 

## Citation

```
@misc{wu2025retailgptpp,
  title   = {E‑commerce GenAI Assistant: Enhancing RetailGPT with RAG, Guardrails and Local LLM Deployment},
  author  = {Wu, Yifan and Li, Zhe and Chen, Mingshi and Zhang, Longping},
  year    = {2025},
  note    = {ELEC 594 Sales Assistant, Rice University}
}
```