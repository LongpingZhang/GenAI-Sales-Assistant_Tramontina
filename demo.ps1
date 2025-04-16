# init docker
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"docker-compose up database`""

# init Rasa Chatbot
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'retailGPT\rasa_chatbot'; conda activate rasachatbot; rasa run`""

Start-Sleep -Seconds 10

# init Rasa Action Server
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'retailGPT\actions_server'; conda activate actionsserver; python -m rasa_sdk --actions actions`""

# init Streamlit Frontend
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'chat_interface'; conda activate chatinterface; cd src; streamlit run app.py --server.fileWatcherType none`""