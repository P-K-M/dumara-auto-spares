# Dumara Auto Spares
## A Django-Based Automotive Spare Parts Marketplace

**Project:** Dumara Auto Spares  
**Category:** E-commerce / Automotive Technology  
**Market:** Kenya  
**Website:** https://www.dumara.co.ke  
**Source Code:** https://github.com/P-K-M/dumara-auto-spares  
**Developer:** Paul M. Karugu

---

## 1. Project Overview

Dumara Auto Spares is an online automotive spare-parts marketplace developed to help customers discover, search for and request automotive spare parts.

The platform is designed around vehicle-based product discovery, catalogue management, customer accounts and online ordering workflows.

The project combines a Django backend with a responsive web interface and integrations designed for the Kenyan automotive market.

## 2. The Problem

Finding suitable automotive spare parts can be challenging when customers have limited information about part references, vehicle compatibility, availability and sourcing options.

Customers may need to search through multiple suppliers or rely on manual enquiries to identify the correct component.

Dumara was developed to provide a more organised online channel for product discovery and spare-parts enquiries.

## 3. The Solution

I developed a Django-powered marketplace with functionality centred on:

- Automotive spare-parts catalogue management.
- Vehicle-based product discovery.
- Search and product filtering.
- Customer registration and account management.
- Shopping cart and checkout workflows.
- Customer part-request submissions.
- Order-related and payment-related workflows.
- Optional AI-assisted catalogue search.

The platform also includes functionality for customers to enquire about parts that are not listed in the catalogue.

## 4. Key Technical Features

### Vehicle-Based Product Discovery
Customers can narrow their searches using vehicle information, including make, model, year and engine details.

### Product Search and Filtering
The application provides catalogue search and filtering functionality, including product categories, brands, prices and conditions.

### Customer Accounts
The accounts application supports customer registration, authentication and account-related functionality.

### Shopping Cart and Checkout
The application includes cart management, checkout and order-related workflows.

### Payment Integration
The source code includes M-Pesa integration components and payment-related workflows, alongside cash-on-delivery support.

Live payment processing depends on the required production configuration and credentials.

### Part Request Functionality
Customers can submit requests for parts that are not available in the displayed catalogue.

### AI-Assisted Functionality
The codebase includes optional AI-assisted catalogue search and chat endpoints designed to support product discovery.

## 5. Technology Stack

- **Backend:** Python, Django
- **Frontend:** HTML5, CSS3, JavaScript
- **Database:** SQLite in the published development configuration
- **Data processing:** Pandas
- **APIs:** Django URL-based API endpoints and integration workflows
- **Payments:** M-Pesa integration components
- **Document generation:** ReportLab
- **Version control:** Git and GitHub

## 6. Development and Architecture

The application is organised into separate Django applications and modules.

- `accounts/` — customer account functionality.
- `parts/` — product catalogue, search, orders and related business logic.
- `parts/ai/` — optional AI-assisted functionality.
- `parts/services/` — payment, notification and supporting services.
- `autoSpares/` — Django project configuration and URL routing.
- `templates/` — application interface.
- `static/` — CSS and JavaScript assets.

This modular structure helps separate application responsibilities and makes the project easier to maintain.

## 7. My Contribution

I developed the application and worked across its backend and frontend components, including:

- Django application structure and configuration.
- Database models and application logic.
- Product catalogue and vehicle-based search functionality.
- Customer-facing templates and interface behaviour.
- Cart, checkout and order workflows.
- Payment integration components.
- API endpoints and supporting services.
- Git-based source-code management and repository documentation.

## 8. Project Links

**Live Website:** https://www.dumara.co.ke

**GitHub Repository:** https://github.com/P-K-M/dumara-auto-spares

## 9. Screenshots

The following screenshots will document the actual application:

1. Homepage and main navigation.
2. Product catalogue and vehicle filters.
3. Product details.
4. Shopping cart.
5. Checkout.
6. Customer account interface.
7. Part request interface.

## 10. Project Status

The project has a live website and a publicly accessible source-code repository.

The public repository is a portfolio-oriented version of the source code. Production databases, private catalogue data and deployment credentials are excluded.

---

**Developed by Paul M. Karugu**  
GitHub: https://github.com/P-K-M