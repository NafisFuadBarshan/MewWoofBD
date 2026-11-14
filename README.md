# 🐾 MewWoofBD

**Love. Care. Treats. Delivered.**

MewWoofBD is a pet care and pet medicine e-commerce platform built for Bangladeshi pet owners. It was developed as a team project for the **Software Engineering Lab (CSE 322)** at the **University of Asia Pacific**, Department of Computer Science & Engineering (Section B-1, submitted 28 May 2025).

The long-term vision is a one-stop digital pet care hub: buy pet medicines and supplies online, consult for help instantly, keep digital health records, learn training and wellness skills, and connect with other pet owners. The version built during the course focuses on the online store, ordering and admin workflow.

---

## Getting Started

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations store accounts       # first run only; then commit the migrations
python manage.py migrate
python manage.py seed_demo                           # optional demo catalogue
python manage.py createsuperuser                     # for /admin/
python manage.py runserver
```

Open <http://127.0.0.1:8000/> (store) and <http://127.0.0.1:8000/admin/> (admin).

Run the automated tests with `python manage.py test`. Selenium login test: see `tests/selenium_login_test.py`.

**Configuration (environment variables):** `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (`1`/`0`), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `BKASH_MERCHANT_NUMBER`, `EMAIL_HOST` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` (emails print to the console if unset), and `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_HOST` to use PostgreSQL instead of SQLite.

**Deploying (e.g. Render):** build `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`, start `gunicorn mewwoof.wsgi`, set `DJANGO_DEBUG=0` plus the variables above. Uploaded product images need persistent or external media storage in production.

---

## Table of Contents

- [Getting Started](#getting-started)
- [Motivation](#motivation)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Software Engineering Process](#software-engineering-process)
- [Screenshots](#screenshots)
- [Design Diagrams](#design-diagrams)
- [Testing](#testing)
- [Project Timeline](#project-timeline)
- [Repository Structure](#repository-structure)
- [Team](#team)

---

## Motivation

Pet owners increasingly want convenient, tech-driven ways to look after their pets: ordering medicines online, reaching experts remotely, and keeping health information in one place. Existing platforms such as **Chewy** (USA) and **PawSquad** (UK/EU) show that this demand is real. MewWoofBD aims to bring a similar, more complete experience to the local market, with local payment methods (bKash / Nagad) and cash on delivery.

**The problem it addresses:** pet owners need a digital-first way to

- purchase pet medicines with doorstep delivery,
- get instant guidance from experts,
- access structured training and care guides, and
- maintain digital pet health records (vaccinations, prescriptions, history).

---

## Features

### Implemented in this project

| Area | Details |
| --- | --- |
| **Product catalogue** | Browse pet medicines, food and accessories with category labels, prices, discount prices, stock levels and product variations |
| **Search** | Search products from the navigation bar |
| **User accounts** | Customer registration and login (username and password) |
| **Shopping cart** | Add and remove items, update quantities, live order summary with subtotal, shipping and tax |
| **Checkout & orders** | Customer order form (name, email, phone, address, city) with **bKash** or **Cash on Delivery**, and an order confirmation page |
| **Admin dashboard** | Django admin for managing items, variations, orders, order items, customer orders and users, with filters by payment method, city and date |
| **Contact page** | Contact form with an embedded map |
| **Automated tests** | Selenium scripts that exercise the login flow |

### Planned / future scope

These are described in the project proposal and are not part of the current build:

- 24/7 chat support, emergency hotline and an AI-powered symptom checker
- Digital pet health records (vaccinations, prescriptions, weight tracking, reminders)
- Vet onboarding, verification and online consultations (chat / voice / video)
- Pet training and wellness guides, including AR-based interactive training
- Community forum and a Lost & Found pet alert system
- Automated medicine refill reminders and order tracking
- Mobile app (iOS and Android) and IoT wearable health monitors

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Backend | **Django** (Python) |
| Frontend | Django templates (HTML / CSS) |
| Database | Relational database, inspected with **DBeaver** |
| Payments | bKash / Cash on Delivery |
| Testing | **Selenium** (Python, ChromeDriver) |
| Version control | Git / GitHub |
| Deployment (planned) | Render |
| Monitoring (planned) | Django logging + Sentry |

> The proposal also outlines React.js for the web frontend, Flutter for mobile, OAuth 2.0 for authentication and AWS/Azure for hosting as part of the full-scale vision.

---

## Software Engineering Process

- **Process model:** Agile (Scrum) with DevOps practices (CI/CD, automated testing)
- **Architecture:** MVC (Model-View-Controller)
- **Security:** Role-based access control (owners, vets, admins) and data encryption

**Planned sprint breakdown (2 weeks each):**

| Sprint | Deliverables |
| --- | --- |
| 1 | Django project setup, user registration and login |
| 2 | Item and Variation models, item display view |
| 3 | Cart and Order models with checkout logic |
| 4 | Admin dashboard with model inlines |
| 5 | Customer order handling (address, payment, email) |
| 6 | Testing, deployment and API integration (e.g. payment gateway) |

---

## Screenshots

### Storefront

| Home | Product listing | Product details |
| --- | --- | --- |
| ![Home page](Screenshots/1.png) | ![Product card](Screenshots/19.png) | ![Product details](Screenshots/18.png) |

### Accounts

| Register | Login |
| --- | --- |
| ![Register](Screenshots/2.png) | ![Login](Screenshots/14.png) |

### Cart & Checkout

| Cart | Order confirmation |
| --- | --- |
| ![Cart](Screenshots/3.png) | ![Order confirmed](Screenshots/20.png) |

### Admin Dashboard

| Django admin | Customer orders |
| --- | --- |
| ![Admin dashboard](Screenshots/5.png) | ![Customer orders](Screenshots/6.png) |

### Contact & Database

| Contact page | Database tables |
| --- | --- |
| ![Contact](Screenshots/8.png) | ![Database](Screenshots/17.png) |

More screenshots (database views and Selenium test scripts) are in the [`Screenshots/`](Screenshots) folder.

---

## Design Diagrams

All diagrams are in the [`Diagrams/`](Diagrams) folder.

- **ER Diagram** (`16.png`): Item, ItemVariation, Variation, Order, OrderItem, CustomerOrder and User
- **UML Class Diagram** (`7.png`)
- **DFD (Level 0)**: Pet Owner, Veterinarian and Admin interacting with the Pet MediCare system and its data stores (Medicines, Pet Profiles, Community Forum)
- **Gantt Chart**: project timeline (also available as `SE_ProjectGanttChart.xlsx`)

---

## Testing

Login behaviour is tested end-to-end with **Selenium** and Chrome. The scripts open the local site, navigate to the login page, fill in credentials, submit the form, take screenshots at each step and verify the post-login home page.

To run Selenium tests yourself you will need:

- Python with `selenium` installed
- [ChromeDriver](https://chromedriver.chromium.org/) matching your Chrome version (update the driver path in the script)
- The Django development server running at `http://127.0.0.1:8000/`

Use your own test account credentials; do not commit real passwords to the repository.

---

## Project Timeline

Planned from **21 January 2025** to **28 May 2025**:

| Task | Start | End |
| --- | --- | --- |
| Project Planning & Analysis | 21 Jan | 28 Jan |
| Set up Django Project | 29 Jan | 28 Feb |
| Design Models + Django | 1 Mar | 13 Mar |
| Create Admin Interface | 14 Mar | 27 Mar |
| Build Views | 28 Mar | 6 Apr |
| Create Templates | 7 Apr | 11 Apr |
| Shopping Cart & Order Logic | 12 Apr | 26 Apr |
| Customer Order System | 27 Apr | 29 Apr |
| User Authentication | 30 Apr | 7 May |
| Selenium Testing | 8 May | 13 May |
| Final Documentation | 14 May | 28 May |

---

## Repository Structure

```
MewWoofBD/
├── manage.py
├── requirements.txt / requirements-dev.txt
├── mewwoof/            # Django project (settings, urls, wsgi)
├── store/              # catalogue, cart, checkout, orders, contact, admin
├── accounts/           # registration, login, logout
├── templates/          # base + store + accounts templates
├── static/css/         # stylesheet
├── tests/              # Selenium login test
├── Diagrams/           # ER, UML, DFD and Gantt chart images
├── Screenshots/        # Original application screenshots
├── SE_Project.docx     # Full project report
└── SE_ProjectGanttChart.xlsx
```

---

## Team

**University of Asia Pacific, Dept. of CSE, CSE 322 (Software Engineering Lab), Section B-1**

| Name | Reg. No. | Role |
| --- | --- | --- |
| Tanvir Rahan Rifat | 22101065 | Project Team Leader |
| Nafis Fuad Barshan | 21201166 | Member |
| Kawsar Mia | 22101060 | Member |

**Submitted to:** Tahmid Taki Rahman, Lecturer, Dept. of CSE, University of Asia Pacific

---

## License

This project was created for academic purposes. Add a license here if you plan to open-source it.
