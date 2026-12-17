# Dumara Auto Spares



A Django-based online automotive spare-parts marketplace project developed for the Kenyan market.



## Project Overview



Dumara Auto Spares is designed to help customers discover automotive spare parts and submit enquiries or orders through an online platform.



The project focuses on catalogue management, vehicle-based product discovery, customer interactions and payment-related workflows.



## Technology Stack



- Python

- Django

- SQLite

- HTML5 and CSS3

- JavaScript

- REST API development

- Pandas

- Git and GitHub



## Key Development Areas



- Automotive spare-parts catalogue management.

- Vehicle make and model-based product discovery.

- Product search and filtering.

- Customer account functionality.

- Customer part requests.

- Order and payment-related workflows.

- M-Pesa payment integration.

- Cash-on-delivery support.

- Email-related functionality.

- Optional AI-assisted functionality.



Individual integrations require appropriate configuration and credentials.



## Project Structure



```text

dumara-auto-spares-public/

â”œâ”€â”€ accounts/

â”œâ”€â”€ autoSpares/

â”œâ”€â”€ parts/

â”œâ”€â”€ static/

â”œâ”€â”€ templates/

â”œâ”€â”€ manage.py

â”œâ”€â”€ requirements.txt

â”œâ”€â”€ .env.example

â””â”€â”€ .gitignore

```



## Local Development Setup



### 1. Clone the repository



```bash

git clone https://github.com/P-K-M/dumara-auto-spares.git

cd dumara-auto-spares

```



### 2. Create a virtual environment



Windows PowerShell:



```powershell

python -m venv .venv

.venv\\Scripts\\Activate.ps1

```



### 3. Install dependencies



```powershell

python -m pip install -r requirements.txt

```



### 4. Configure environment variables



Create a local `.env` file using `.env.example` as a reference.



Replace the placeholders with your own development configuration. Never commit `.env` or publish credentials.



### 5. Apply migrations



```powershell

python manage.py migrate

```



### 6. Start the development server



```powershell

python manage.py runserver

```



Open http://127.0.0.1:8000/ in your browser.



## Security



- Keep production credentials outside the repository.

- Set `DEBUG=False` in production.

- Configure `ALLOWED\_HOSTS` appropriately.

- Never commit databases, customer information, private uploads or backups.



## Project Status



This repository is a source-code portfolio version of Dumara Auto Spares. Production databases, private catalogue data and deployment credentials are excluded.



## Author



Paul M. Karugu



GitHub: https://github.com/P-K-M



Website: https://www.dumara.co.ke

## Project Case Study

A detailed breakdown of the Dumara Auto Spares project, including the problem addressed, solution, technical architecture, key features, technologies used, and development contributions.

**[Read the Dumara Auto Spares Project Case Study](docs/DUMARA_CASE_STUDY.md)**
