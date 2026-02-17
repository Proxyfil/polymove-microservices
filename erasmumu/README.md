# Erasmumu Service

A microservice for managing internship offers abroad. Built with Go, Gin framework, and MongoDB.

## Features

- **Create** new internship offers
- **Read** offers with filtering by domain or city
- **Update** existing offers
- **Delete** offers
- Only returns offers marked as `available: true`

## Data Model

Each offer contains:
- **ID**: MongoDB ObjectID
- **Title**: Job title
- **Link**: Application URL
- **City**: Location of the internship
- **Domain**: Field/Industry (e.g., Software Engineering, Data Science)
- **Salary**: Monthly salary in euros
- **StartDate**: Internship start date
- **EndDate**: Internship end date
- **Available**: Boolean flag for availability

## API Endpoints

### Create Offer
```bash
POST /offer
Content-Type: application/json

{
  "title": "Software Engineer Intern",
  "link": "https://example.com/offer",
  "city": "Paris",
  "domain": "Software Engineering",
  "salary": 1200,
  "startDate": "2026-06-01T00:00:00Z",
  "endDate": "2026-08-31T00:00:00Z",
  "available": true
}
```

### Get Offer by ID
```bash
GET /offer/:id
```

### Get All Available Offers
```bash
GET /offer
```

### Filter by Domain
```bash
GET /offer?domain=Software%20Engineering
```

### Filter by City
```bash
GET /offer?city=Paris
```

### Update Offer
```bash
PUT /offer/:id
Content-Type: application/json

{
  "salary": 1500,
  "available": true
}
```

### Delete Offer
```bash
DELETE /offer/:id
```

### Health Check
```bash
GET /health
```

## Running with Docker

The service is configured in the `docker-compose.yml` file:

```bash
docker compose up -d erasmumu-service mongodb
```

The service will be available at `http://localhost:8081`

## Environment Variables

- `MONGODB_URI`: MongoDB connection string (default: `mongodb://mongodb:27017`)
- `PORT`: Service port (default: `8080`)

## Technology Stack

- **Language**: Go 1.21
- **Framework**: Gin
- **Database**: MongoDB
- **Container**: Docker

## Notes

- Offers with `available: false` are not returned in GET requests
- All timestamps should be in ISO 8601 format
- The service uses a multi-stage Docker build for optimal image size
