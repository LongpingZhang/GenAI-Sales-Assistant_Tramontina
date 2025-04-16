import pandasai as pai
from pandasai_openai import OpenAI
from pandasai import Agent
import pandas as pd
import os
import openai
import pdb
import sys
import warnings
from pandasai_litellm import LiteLLM

sys.stdout.reconfigure(encoding='utf-8')
warnings.simplefilter(action='ignore', category=FutureWarning)

global openai_api_key
openai_api_key = os.getenv("OPENAI_API_KEY")

from pandasai.helpers.logger import Logger

class Logger(Logger):
    def log():
        return


def filter_by_keyword(data, query):
    """
    Filters the product data based on the user query using OpenAI's GPT-4o model.
    
    Parameters:
        data (pd.DataFrame): The product data containing a 'Product Title' column.
        query (str): The user query to filter the product data.
    
    Returns:
        list: A list of product titles that match the user query.
    """
    
    client = openai.OpenAI(
        api_key=openai_api_key,
    )
    
    prompt = f"""
    You are a helpful assistant designed to filter product data based on user queries.

    The user query is: "{query}"

    Please return at most 5 keywords that is most relevant to the user query.

    Only return a list of keywords split by ', ', nothing else.
    """

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
    )
    keywords = response.choices[0].message.content.strip().split(", ")

    recommend_products = pd.DataFrame()
    
    for keyword in keywords:
        temp_df = data[data['Product Title'].str.contains(keyword, case=False)]
        recommend_products = pd.concat([recommend_products, temp_df])

    # Remove duplicate rows (if any)
    recommend_products = recommend_products.drop_duplicates()
    
    return recommend_products['Product Title'].tolist()

def format_chat_history(history):
    history_str = ""
    for i, (user_q, ai_r) in enumerate(history[-5:]):  # Only include last 5 turns
        history_str += f"User: {user_q}\nAI: {ai_r}\n"
    return history_str

def pai_processing(data, query, llm, chat_history, first_query=True):
    """
    Processes the product data using pandasai and OpenAI's GPT-4o model with chat history.
    """
    pai.config.set({
        "llm": llm,
    })
    
    if first_query:
        data = data.dropna(subset=['Product Title'])
        data.set_index('Product Title', inplace=True, drop=False)
        recommend_products = filter_by_keyword(data, query)

        filtered_data = pai.DataFrame(data.loc[recommend_products])
    else:
        filtered_data = pai.DataFrame(data)
    
    history_str = format_chat_history(chat_history)

    prompt = f"""
    You are an intelligent product recommendation assistant.

    {history_str}
    Now, the user query is: "{query}"

    1. First, understand the user's intent clearly. They may be describing a use case, a personal preference, or specific product needs. Feel free to interpret implicit requirements (e.g., kitchen use, portability, budget-friendly).

    2. Based on your understanding, provide a brief explanation of how you're interpreting the user's needs. Be helpful and conversational, like a smart assistant.

    3. Then, present a concise, easy-to-read list of up to 5 recommended products from the provided data. For each product, include:
    - Product title (1 line max)
    - MAP or MSRP price (1 line max)

    Be clear and helpful, but avoid redundancy or overly long text. The tone should be professional yet friendly.

    Only make recommendations from the dataset provided. Do not include duplicate products in the recommendations.
    """
    
    pai_response = filtered_data.chat(prompt)
    
    # Save chat to history
    ## if response is in dataframe
    if pai_response.type != "string":
        chat_history.append((query, pai_response.value.to_string()))
        pai_response = pai_response.value
    else:   
        chat_history.append((query, pai_response.value.strip()))
        pai_response = pai_response.value.strip()
    
    return pai_response, filtered_data


def main():
    if openai_api_key is None:
        print("Error: OPENAI_API_KEY environment variable not set.")
        return

    try:
        data = pd.read_csv("retailGPT/datasets/TUSA_products_export.csv", encoding='utf-8')
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return

    # llm = OpenAI(api_token=openai_api_key)
    llm = LiteLLM(
        model="gpt-4o", 
        temperature=0.5,
    )
    chat_history = []
    filtered_data = data
    first_query = True

    print("✅ CSV loaded. You can now chat with the AI.")
    print("Type 'exit' to quit.\n")

    while True:
        query = input("🧠 You: ")
        if query.lower() in ["exit", "quit"]:
            print("👋 Exiting. Goodbye!")
            break
        
        try:
            response, filtered_data = pai_processing(filtered_data, query, llm, chat_history, first_query)
            first_query = False
            print(f"🤖 AI: {response}")
        except Exception as e:
            pdb.set_trace()
            print(f"Error processing query: {e}")
            continue
        

if __name__ == "__main__":
    main()