# ThinxFresh Device Management API

## Project Overview

ThinxFresh Device Management API is a RESTful API built using Django
REST Framework and PostgreSQL for managing IoT devices.

It provides endpoints to register, retrieve, update, filter, search, and
delete device records.

## Technologies Used

-   Python
-   Django
-   Django REST Framework
-   PostgreSQL
-   drf-spectacular
-   Swagger UI
-   Postman
-   Git and GitHub

## Features

-   Device registration and management
-   GET, POST, PUT, PATCH, and DELETE operations
-   Input validation and custom error handling
-   Unique identifier validation
-   IMEI checksum validation using the Luhn algorithm
-   Device filtering and searching
-   Sorting and pagination
-   Soft deletion
-   Read-only and immutable field protection
-   Swagger API documentation

## Project Setup

### 1. Clone the repository

Replace `YOUR_USERNAME` with your GitHub username.

``` bash
git clone https://github.com/YOUR_USERNAME/thinxFresh-device-api.git
cd thinxFresh-device-api
```

### 2. Create a virtual environment

``` bash
python -m venv .venv
```

### 3. Activate the virtual environment

On Windows:

``` bash
.venv\\Scripts\\activate
```

### 4. Install dependencies

``` bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Configure your Django secret key and PostgreSQL database credentials
using a `.env` file, if your project uses one.

Do not commit `.env` files or credentials to GitHub.

### 6. Apply database migrations

``` bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Start the development server

``` bash
python manage.py runserver
```

The API will be available at:

`http://127.0.0.1:8000/`

## API Endpoints

  Method   Endpoint                  Description
  -------- ------------------------- ---------------------------
  GET      `/api/v1/devices/`        List devices
  POST     `/api/v1/devices/`        Register a device
  GET      `/api/v1/devices/{id}/`   Retrieve a device
  PUT      `/api/v1/devices/{id}/`   Replace device data
  PATCH    `/api/v1/devices/{id}/`   Partially update a device
  DELETE   `/api/v1/devices/{id}/`   Soft-delete a device

## API Documentation

Start the development server, then open:

-   Swagger UI: `http://127.0.0.1:8000/api/docs/`
-   ReDoc: `http://127.0.0.1:8000/api/redoc/`
-   OpenAPI Schema: `http://127.0.0.1:8000/api/schema/`

## Running Tests

Run the API tests with:

``` bash
python manage.py test api
```

## Notes

-   Ensure PostgreSQL is running and your database settings are
    configured before starting the application.
-   Keep secrets, database passwords, virtual environments, and local
    database files out of version control.
-   The API's validation rules are implemented in the project
    serializers and views.

## Author

ThinxFresh Device Management API Project
