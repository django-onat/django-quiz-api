# Quiz API Engineering assignment

## Overview

This project provides backend for building a simple multi-choice quiz application. 

## Tech Stack

- Django
- Django REST Framework
- PostgreSQL
- Docker & Docker Compose
- JWT Authentication through (djangorestframework-simplejwt)
- drf-spectacular (for API documentation)
- pytest & pytest-django (for testing the api)

## Requirements

- Docker
- Docker Compose

## Quick Start

```bash
# Start the application
docker-compose up -d
```

## Access Points

- **API Base URL**: http://localhost:8000/api/
- **Swagger Documentation**: http://localhost:8000/api/schema/swagger-ui/
- **ReDoc Documentation**: http://localhost:8000/api/schema/redoc/
- **Django Admin**: http://localhost:8000/admin/

## Authentication

The API uses JWT (JSON Web Tokens) for authentication.

### Obtaining Tokens

```bash
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "john_creator", "password": "password123"}'
```

## Running Tests

```bash
# Run all API tests
docker-compose exec django-backend pytest quiz/test_api.py -v
```

## Project Structure
```
quiz/
├── models.py          
├── serializers.py     
├── views.py           
├── urls.py            
├── admin.py           
└── test_api.py    # Functional requirement tests
```

## Key Features

What we can do with this API:
- CRUD operations for quizzes, answers, questions
- Keeping track of user sessions
- Viewing result of the quizzes, checking how many people accepted invitations
- User registration and login system

## API Endpoints

API endpoints are best viewed through swagger ( using drf-spectacular )
http://localhost:8000/api/schema/swagger-ui/

## Design Decisions

Since the development time was limited, I tried to focus on implementing base features as effectively as possible.
I went for the quick wins and valid security concerns.

Utilizing drf serializers to as much as I can, I kept a uniform structure, while not losing on data validation.
I was planning to initially use a token based access system for the quizzes, however, 
as I didn't want to create an actual email flow, this became problematic. I instead went with creating a basic user
authentication system. Since we're not verifying user emails, this system isn't safe in its current form,
however I think it's a better demo this way.

Instead of building an admin panel from ground up, I used the django admin panel. Due to nested inlines 
not being supported quiz view lacks the answers (Choices) for the questions

I initially used id's for the quizzes, however this is a security concern as people can query the 
endpoints incrementally. So I switched for UUID.

I tried to push the logic to the database as much as possible and optimized the queries. 

Separation of the quiz, question and answer was natural, it mimics the same structure used by industry leading companies. This allows viewing questions, and submitting answers one by one.

Current system allows users to continue their sessions. We're not utilizing any in-memory databases, however our accesses to the database are optimized.

It is possible that this system can benefit from it if there would be popular quizzes that is being hit a lot.

During question ordering, I wanted to have a drag and drop system for it on admin interface, however I opted out of it.
Also haven't optimized ordering logic, switching question order is bit more difficult currently. However, an efficient frontend system can be easily built even in it's current state. 

There were some cases where the requirements could have interpreted multiple ways, I opted for not limiting the api if 
explicitly not necessary. Like not having any correct answers for a question, or having multiple correct answers.

I aimed to avoid overengineering the project while following the most recently accepted best practices.

For the testing I went with behavioural driven development, I have experience with Cucumber, however as this is a technical demo I found it to be overkill to use. Instead I mapped the functional requirements to the tests.
## Development Commands

```bash
# View logs
docker-compose logs -f django-backend

# Access Django shell
docker-compose exec django-backend python manage.py shell

# Create a superuser
docker-compose exec django-backend python manage.py createsuperuser

# Run migrations
docker-compose exec django-backend python manage.py migrate

# Rebuild containers after adding packages
docker-compose up --build

# Stop the application
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v
```

