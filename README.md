# Countries API

A RESTful API that fetches country data from external APIs, stores it in a database, and provides CRUD operations.

## Features

- Fetches country data from [restcountries.com](https://restcountries.com/)
- Gets currency exchange rates from [open.er-api.com](https://open.er-api.com/)
- Calculates estimated GDP based on population and exchange rates
- Stores data in a database for efficient access
- Provides RESTful API endpoints for CRUD operations
- Includes filtering and sorting options
- Generates and serves summary images

## API Endpoints

- `POST /countries/refresh/`: Fetch all countries and exchange rates, then cache them in the database
- `GET /countries/`: Get all countries from the DB (supports filters and sorting)
  - Query parameters:
    - `region`: Filter by region (e.g., `?region=Africa`)
    - `currency`: Filter by currency code (e.g., `?currency=NGN`)
    - `sort`: Sort by GDP (e.g., `?sort=gdp_desc`)
- `GET /countries/{name}/`: Get one country by name
  - Optional query parameter: `?refresh=true` to force fetching from external API
- `DELETE /countries/{name}/`: Delete a country record
- `GET /status/`: Show total countries and last refresh timestamp
- `GET /countries/image/`: Serve summary image

## Country Fields

- `id`: Auto-generated
- `name`: Required
- `capital`: Optional
- `region`: Optional
- `population`: Required
- `currency_code`: Required
- `exchange_rate`: Required
- `estimated_gdp`: Computed from population × random(1000–2000) ÷ exchange_rate
- `flag_url`: Optional
- `last_refreshed_at`: Auto timestamp

## Setup

### Local Development

1. Clone the repository
   ```
   git clone https://github.com/yourusername/countries-api.git
   cd countries-api
   ```

2. Create and activate a virtual environment
   ```
   python -m venv myenv
   source myenv/bin/activate  # On Windows: myenv\Scripts\activate
   ```

3. Install dependencies
   ```
   pip install -r requirements.txt
   ```

4. Configure environment variables by creating a `.env` file in the project root

5. Run migrations
   ```
   python manage.py migrate
   ```

6. Run the development server
   ```
   python manage.py runserver
   ```

### Database Setup

#### SQLite (Development)

The default configuration uses SQLite which requires no additional setup.

#### MySQL (Production)

1. Install MySQL and create a database
   ```
   CREATE DATABASE countries_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'countries_user'@'localhost' IDENTIFIED BY 'your_password';
   GRANT ALL PRIVILEGES ON countries_db.* TO 'countries_user'@'localhost';
   FLUSH PRIVILEGES;
   ```

2. Install the MySQL client for Python
   ```
   pip install mysqlclient
   ```

3. Update your `.env` file with MySQL configuration

4. Run migrations
   ```
   python manage.py migrate
   ```

### Deployment

1. Set up a server (Railway, Heroku, AWS, etc.)

2. Configure environment variables on your hosting platform

3. Deploy the code to your chosen platform

4. Run migrations on the server

5. Make sure the media directory is properly configured for storing images

## Environment Variables

Create a `.env` file in the project root with the following variables:

```
# Django settings
DEBUG=True
SECRET_KEY=your_secret_key_here

# Database settings (Default SQLite)
# Uncomment and update for MySQL
# DB_ENGINE=django.db.backends.mysql
# DB_NAME=countries_db
# DB_USER=root
# DB_PASSWORD=password
# DB_HOST=localhost
# DB_PORT=3306

# API endpoints
COUNTRIES_API_URL=https://restcountries.com/v2/all?fields=name,capital,region,population,flag,currencies
EXCHANGE_RATE_API_URL=https://open.er-api.com/v6/latest/USD
```
# drf_project-
