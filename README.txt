Assignment-3 SWE-645
--------------------

Team Members:
------------
Karthik Prudhivi G01543977
Divya Soni G01543146

Below is a complete documentation draft you can place in your `README.md` and also adapt into your report PDF. It includes installation, setup, deployment, testing, tools used, and the Kubernetes application URL. I’ve written it from the beginning so the TA can reproduce the project.

---

# Student Survey Application

## Project Overview

This project is a full-stack Student Survey Application developed using React.js for the frontend and FastAPI with SQLModel/SQLAlchemy for the backend. The application allows prospective students to fill out and submit a survey about their campus visit. Submitted survey data is stored in Amazon RDS MySQL. The application supports full CRUD functionality, meaning users can create, view, update, and delete survey records.

The application was containerized using Docker, deployed on a Kubernetes cluster, and managed using Helm charts.

## Technology Stack

Frontend:

* React.js
* Axios
* React Router DOM
* CSS

Backend:

* FastAPI
* SQLModel
* SQLAlchemy
* PyMySQL
* Uvicorn

Database:

* Amazon RDS MySQL

DevOps and Deployment:

* Docker
* Kubernetes
* Helm

Testing Tools:

* Postman
* Swagger UI

Cloud Platform:

* Amazon Web Services (AWS)
* Amazon RDS MySQL

---

# Features Implemented

The application provides the following functionality:

* Submit a new student survey
* View all submitted surveys
* View a specific survey by ID
* Update an existing survey
* Delete a survey
* Store survey data in Amazon RDS MySQL
* Deploy frontend and backend as separate pods on Kubernetes
* Manage Kubernetes deployment using Helm charts

---

# Project Structure

```text
HW3/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SurveyForm.js
│   │   │   ├── SurveyList.js
│   │   │   └── EditSurvey.js
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── App.js
│   │   └── App.css
│   ├── package.json
│   └── Dockerfile
│
├── helm/
│   └── student-survey/
│       ├── Chart.yaml
│       ├── values.yaml
│       └── templates/
│           ├── backend-deployment.yaml
│           ├── backend-service.yaml
│           ├── frontend-deployment.yaml
│           └── frontend-service.yaml
│
├── k8s/   (optional plain manifests if included)
│
└── README.md
```

---

# Functional Requirements Covered

The application satisfies the following requirements:

* React.js is used to build the frontend of the Student Survey application
* FastAPI and SQLModel/SQLAlchemy are used to implement the backend REST APIs and persistence layer
* CRUD operations are supported
* Docker is used to containerize frontend and backend
* Kubernetes is used to deploy the containerized application
* Helm charts are used for Kubernetes deployment
* One frontend pod and one backend pod are created
* Amazon RDS MySQL is used for persistence
* Postman and Swagger UI are used for backend API testing

---

# Survey Fields Implemented

The application stores survey details including:

* First Name
* Last Name
* Street Address
* City
* State
* Zip Code
* Telephone
* Email
* Date of Survey
* What they liked most about the campus
* How they became interested in the university
* Recommendation likelihood
* Comments

The application also includes selectable options for:

* Liked most: Students, Location, Campus, Atmosphere, Dorm Rooms, Sports
* Interest source: Friends, Television, Internet, Other

---

# Installation and Setup Instructions

## Prerequisites

Before running this project, make sure the following are installed:

* Python 3.10 or later
* Node.js and npm
* Docker Desktop
* Kubernetes enabled in Docker Desktop
* Helm
* MySQL client or MySQL Workbench
* AWS account with access to Amazon RDS
* Postman

---

# Step 1: Backend Setup

Open a terminal and go to the backend folder:

```cmd
cd D:\MSCS\SWE_645\HW3\backend
```

Create and activate a virtual environment:

```cmd
python -m venv venv
venv\Scripts\activate
```

Install backend dependencies:

```cmd
pip install fastapi uvicorn sqlmodel sqlalchemy pymysql cryptography
```

You can also install using `requirements.txt`:

```cmd
pip install -r requirements.txt
```

## Backend files

The backend contains:

### `models.py`

Defines the `Survey` SQLModel table.

### `schemas.py`

Defines request/update schemas for creating and updating survey records.

### `database.py`

Handles the database connection.

### `main.py`

Defines FastAPI routes and CRUD operations.

---

# Step 2: Amazon RDS MySQL Setup

Amazon RDS MySQL was used as the persistence layer.

## RDS configuration used

* Engine: MySQL
* Database name: `studentdb`
* Username: `admin`
* Port: `3306`
* Region: `us-east-1`

The backend connects to RDS using a connection string similar to:

```python
mysql+pymysql://admin:<PASSWORD>@<RDS-ENDPOINT>:3306/studentdb
```

## Database connectivity verification

The RDS endpoint was tested successfully using:

```powershell
Test-NetConnection <RDS-ENDPOINT> -Port 3306
```

The MySQL client was used to connect:

```cmd
mysql -h <RDS-ENDPOINT> -P 3306 -u admin -p
```

Inside MySQL:

```sql
SHOW DATABASES;
USE studentdb;
SHOW TABLES;
SELECT * FROM survey;
```

This confirmed that survey data was stored in Amazon RDS.

---

# Step 3: Run Backend Locally

From the backend folder:

```cmd
uvicorn app.main:app --reload
```

The backend runs at:

```text
http://127.0.0.1:8000
```

Swagger API docs are available at:

```text
http://127.0.0.1:8000/docs
```

---

# Step 4: Backend API Testing

The backend was tested using both Swagger UI and Postman.

## Endpoints implemented

### Create a survey

`POST /surveys`

### View all surveys

`GET /surveys`

### View a survey by ID

`GET /surveys/{survey_id}`

### Update a survey

`PUT /surveys/{survey_id}`

### Delete a survey

`DELETE /surveys/{survey_id}`

## Sample JSON payload

```json
{
  "first_name": "John",
  "last_name": "Doe",
  "street_address": "123 Main St",
  "city": "Fairfax",
  "state": "VA",
  "zip_code": "22030",
  "telephone": "1234567890",
  "email": "johndoe@gmail.com",
  "survey_date": "2026-04-12",
  "liked_most": "Campus",
  "interest_source": "Friends",
  "recommendation_likelihood": "Likely",
  "comments": "Great campus visit"
}
```

---

# Step 5: Frontend Setup

Open a new terminal and go to the frontend folder:

```cmd
cd D:\MSCS\SWE_645\HW3\frontend
```

Install frontend dependencies:

```cmd
npm install
```

Run the frontend:

```cmd
npm start
```

The React application runs at:

```text
http://localhost:3000
```

## Frontend components

### `SurveyForm.js`

Used to submit a new survey.

### `SurveyList.js`

Displays all submitted surveys.

### `EditSurvey.js`

Allows updating an existing survey.

### `api.js`

Defines the Axios base URL for backend communication.

For local and port-forward testing, the frontend used:

```javascript
baseURL: "http://localhost:8000"
```

---

# Step 6: Frontend Functionality

The frontend supports the following features:

* Submit a survey using the form
* View all surveys in a table
* Edit a selected survey
* Delete a survey
* Display records fetched from Amazon RDS through the backend

The frontend UI was styled using CSS to provide a cleaner layout with:

* header navigation
* card-based layout
* styled table
* styled buttons
* improved form spacing

---

# Step 7: Docker Containerization

## Backend Dockerfile

The backend Dockerfile was created inside the `backend` folder and used to build the FastAPI image.

Build the backend image:

```cmd
cd D:\MSCS\SWE_645\HW3\backend
docker build -t student-survey-backend .
```

## Frontend Dockerfile

The frontend Dockerfile was created inside the `frontend` folder and used to build the React/Nginx image.

Build the frontend image:

```cmd
cd D:\MSCS\SWE_645\HW3\frontend
docker build -t student-survey-frontend .
```

## Verify images

```cmd
docker images
```

Both images should appear in the output.

---

# Step 8: Kubernetes Deployment

Kubernetes was enabled through Docker Desktop.

## Verify Kubernetes

```cmd
kubectl get nodes
```

## Deploy application using Helm

The project was deployed using Helm rather than plain YAML.

---

# Step 9: Helm Chart Setup

Helm chart folder:

```text
D:\MSCS\SWE_645\HW3\helm\student-survey
```

It contains:

* `Chart.yaml`
* `values.yaml`
* `templates/backend-deployment.yaml`
* `templates/backend-service.yaml`
* `templates/frontend-deployment.yaml`
* `templates/frontend-service.yaml`

## Important Helm configuration

The backend deployment passes the RDS connection string through the `DATABASE_URL` environment variable.

Helm values were updated to include:

* frontend image repository and tag
* backend image repository and tag
* MySQL RDS database URL

## Validate Helm chart

```cmd
cd D:\MSCS\SWE_645\HW3\helm\student-survey
helm lint .
```

## Deploy or upgrade the release

```cmd
helm upgrade --install student-survey .
```

## Verify Helm release

```cmd
helm list
```

---

# Step 10: Verify Kubernetes Resources

After Helm deployment, verify the resources:

```cmd
kubectl get pods
kubectl get services
kubectl get deployments
```

Expected result:

* one backend pod in Running state
* one frontend pod in Running state
* services created for frontend and backend

---

# Step 11: Port Forwarding for Local Access

Since the application was deployed on a local Kubernetes cluster, port forwarding was used to access it.

Open two separate terminals.

## Terminal 1: Frontend

```cmd
cd D:\MSCS\SWE_645\HW3\helm\student-survey
kubectl port-forward service/student-survey-frontend-service 3000:80
```

## Terminal 2: Backend

```cmd
cd D:\MSCS\SWE_645\HW3\helm\student-survey
kubectl port-forward service/student-survey-backend-service 8000:8000
```

Do not close these terminals while testing.

---

# Application URLs

The application was deployed on Kubernetes and accessed locally through port-forwarding.

## Frontend URL

```text
http://localhost:3000
```

## Backend Swagger URL

```text
http://localhost:8000/docs
```

These URLs should be included in the README because the application does not need to remain live for grading.

---

# Step 12: End-to-End Demonstration of Working Code

The following working flow was demonstrated:

## Backend

* FastAPI server started successfully
* Swagger API documentation accessible
* CRUD endpoints tested successfully using Swagger and Postman

## Frontend

* React UI loaded successfully
* Survey form submitted new records
* Survey list displayed records retrieved from backend
* Existing records could be edited
* Records could be deleted

## Database

* Survey records stored in Amazon RDS MySQL
* Verified by running SQL queries against `studentdb.survey`

## Kubernetes

* frontend pod running
* backend pod running
* application accessible through port-forwarding

## Helm

* application deployed using Helm
* release visible through `helm list`

---

# How to Redeploy the Project

If the TA or instructor wants to replicate and redeploy the application, they should follow this order:

## Backend

```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Frontend

```cmd
cd frontend
npm install
npm start
```

## Docker

```cmd
cd backend
docker build -t student-survey-backend .

cd ../frontend
docker build -t student-survey-frontend .
```

## Helm/Kubernetes

```cmd
cd ../helm/student-survey
helm lint .
helm upgrade --install student-survey .
kubectl get pods
kubectl get services
```

## Access

```cmd
kubectl port-forward service/student-survey-frontend-service 3000:80
kubectl port-forward service/student-survey-backend-service 8000:8000
```

Then open:

* `http://localhost:3000`
* `http://localhost:8000/docs`

---

# Troubleshooting Notes

## If Helm is not recognized

Install Helm and ensure it is available in system PATH.

## If Kubernetes context is not set

Enable Kubernetes in Docker Desktop and verify:

```cmd
kubectl config current-context
kubectl get nodes
```

## If frontend cannot reach backend

Ensure `src/services/api.js` uses:

```javascript
baseURL: "http://localhost:8000"
```

for local/port-forward testing.

## If backend shows no surveys

Verify that the backend pod is using the correct RDS-enabled `database.py` and that the Helm deployment is rebuilt with the updated backend image.

## If RDS cannot be reached

Check:

* RDS endpoint
* security group inbound rule for port 3306
* public accessibility
* `Test-NetConnection`

---

# Tools Used

This project used the following tools and technologies:

* React.js
* FastAPI
* SQLModel
* SQLAlchemy
* PyMySQL
* Uvicorn
* Node.js
* npm
* Axios
* React Router DOM
* Docker
* Docker Desktop
* Kubernetes
* Helm
* Amazon Web Services (AWS)
* Amazon RDS MySQL
* MySQL Client / MySQL CLI
* Postman
* Swagger UI
* Visual Studio Code
* Windows Command Prompt / PowerShell

---

# References

React.js official documentation
FastAPI official documentation
SQLModel documentation
SQLAlchemy documentation
Docker official documentation
Kubernetes official documentation
Helm official documentation
AWS RDS documentation
Postman documentation

---

# Video Demonstration Contents

The submitted video covers:

* project overview and architecture
* project folder structure
* backend API demo in Swagger/Postman
* frontend demo
* create, read, update, delete flow
* Docker images
* `kubectl get pods`
* `kubectl get services`
* `helm list`
* MySQL query showing records in RDS
* final running application on Kubernetes

---

# Final Notes

This project demonstrates a complete full-stack cloud-native application workflow:

* frontend development
* backend API development
* database persistence using Amazon RDS
* Docker containerization
* Kubernetes deployment
* Helm-based deployment management

The application was successfully tested end to end.

---