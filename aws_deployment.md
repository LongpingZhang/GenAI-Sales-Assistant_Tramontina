# AWS Deployment
This document describes how we deployed the GenAI assistant on an AWS EC2 instance using **docker-compose**, with three application components (**Rasa Core**, **Actions Server**, and **Streamlit UI**) and a **Redis** container, managed via **NGINX** as a reverse proxy. 

The deployment also included setting up environment variables and auto-start configuration.

## EC2 Instance Specifications
* **Operating System**: Ubuntu
* **EC2 Instance Type**: t2.medium
* **RAM**: 4GB, using smaller RAM may have docker build issues
* **Disk Space**: 30GB (about 10GB left after successfully hosting the app)

## Code Structure
- `retailGPT/`
    - `rasa_chatbot/`
        - [`Dockerfile.rasa`](./retailGPT/rasa_chatbot/Dockerfile.rasa): dockerfile for the Rasa NLU chatbot service (Rasa Core)
        - `models/`: includes trained Rasa policies used to predict chatbot actions throughout conversation
    - `actions_server/`
        - [`Dockerfile.actions`](./retailGPT/actions_server/Dockerfile.actions): dockerfile for the Rasa custom actions server (Actions Server)
- `chat_interface/`
    - [`Dockerfile`](./chat_interface/Dockerfile): dockerfile for the frontend (Streamlit UI)
- [`docker-compose.yml`](docker-compose.yml): define all services
- `.env.aws`: define environment variables used in `docker-compose.yml`
    - `OPENAI_API_KEY`: for the GPT model used in Actions Server
    - `RASA_HOST`: `http://rasa:5005`
    - `ACTIONS_ENDPOINT_URL`: `http://actions:5055/webhook`
    - `REDIS_HOST`: `database`

**Note**: 
* If there's any update on environment variables, please update the `.env.aws` file on our AWS EC2 instance, which is the default file used in auto-start configuration.

* Be sure to upload trained Rasa policies to the folder `retailGPT/rasa_chatbot/models/`

## Launch the App on our EC2 Mannually
After installing docker on EC2 and ensuring the command `docker-compose` is available, run:
```
cd [project-root]

docker-compose up --env-file .env.aws up rasa actions demo database
```

Services: 
* **rasa**: Rasa Core
* **actions**: Actions Server
* **demo**: Streamlit UI
* **database**: Redis

## Nginx for Reverse Proxy
**Install Nginx**
```
sudo apt update
sudo apt install nginx
```

**Configure Nginx**
```
sudo nano /etc/nginx/sites-available/default
```

Replace the content with the following:
```
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://localhost:8501;
        
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Check Nginx Configuration and Start**
```
sudo nginx -t
sudo systemctl start nginx
```

## Auto-start Configuration
We created auto-start tasks that execute every time when the system starts or reboots by creating Linux services with systemd.

**Auto-start of Docker-daemon**
```
sudo systemctl enable docker
```

**Auto-start of docker-compose**

Create systemd service
```
sudo nano /etc/systemd/system/retailGPT.service
```

Use the following template:
```
[Unit]
Description=RetailGPT App
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
WorkingDirectory=/home/ubuntu/[your-project-folder]
ExecStart=/usr/local/bin/docker-compose up --env-file .env.aws up rasa actions demo database
ExecStop=/usr/local/bin/docker-compose down
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

Refresh systemd daemon to apply changes
```
sudo systemctl daemon-reload
sudo systemctl restart retailGPT.service
```

**Auto-start of Nginx**
```
sudo systemctl enable nginx
```