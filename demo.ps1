# 启动 Rasa Chatbot
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'retailGPT\rasa_chatbot'; conda activate retailgpt; rasa run`""

Start-Sleep -Seconds 10

# 启动 Rasa Action Server
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'retailGPT\actions_server'; conda activate retailgpt; python -m rasa_sdk --actions actions`""

# 启动 Streamlit 前端
Start-Process -FilePath "powershell" -ArgumentList "-NoExit -Command `"cd 'chat_interface'; conda activate retailgpt; cd src; streamlit run app.py --server.fileWatcherType none`""