
Requirements: Python 3.14, PostgreSQL, Git.

Instructions for the PowerShell terminal.

1. Download the source code:
   ```
   git clone https://github.com/asiarogalska/nutrition_app.git
   cd nutrition_app
   ```

2. Create a virtual environment:
   ```
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the libraries:
   ```
   pip install -r requirements.txt
   ```

4. Start the PostgreSQL server and create an empty database named nutrition_db, e.g. by entering the following command in the Query Tool in pgAdmin after connecting to the existing postgres database:
   ```
   CREATE DATABASE nutrition_db;
   ```

5. Navigate to the application directory and create the .env file from the provided .env.example template:
   ```
   cd app
   Copy-Item .env.example .env
   ```

6. Generate a unique Django secret key and complete the .env file, including the DJANGO_SECRET_KEY variable and the DB_PASSWORD variable with the PostgreSQL user's password:
   ```
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

7. Create the relational database structure:
   ```
   python manage.py migrate
   ```

8. Import the data:
   ```
   python manage.py import_fndds
   python manage.py import_recipes
   ```

9. Start the system:
   ```
   python manage.py runserver
   ```

10. Open the application in a web browser at:
    http://127.0.0.1:8000/
