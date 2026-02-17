package models

import (
	"time"

	"go.mongodb.org/mongo-driver/bson/primitive"
)

type Offer struct {
	ID        primitive.ObjectID `json:"id" bson:"_id,omitempty"`
	Title     string             `json:"title" bson:"title" binding:"required"`
	Link      string             `json:"link" bson:"link" binding:"required"`
	City      string             `json:"city" bson:"city" binding:"required"`
	Domain    string             `json:"domain" bson:"domain" binding:"required"`
	Salary    float64            `json:"salary" bson:"salary" binding:"required"`
	StartDate time.Time          `json:"startDate" bson:"startDate" binding:"required"`
	EndDate   time.Time          `json:"endDate" bson:"endDate" binding:"required"`
	Available bool               `json:"available" bson:"available"`
}

type CreateOfferRequest struct {
	Title     string    `json:"title" binding:"required"`
	Link      string    `json:"link" binding:"required"`
	City      string    `json:"city" binding:"required"`
	Domain    string    `json:"domain" binding:"required"`
	Salary    float64   `json:"salary" binding:"required"`
	StartDate time.Time `json:"startDate" binding:"required"`
	EndDate   time.Time `json:"endDate" binding:"required"`
	Available bool      `json:"available"`
}

type UpdateOfferRequest struct {
	Title     string    `json:"title"`
	Link      string    `json:"link"`
	City      string    `json:"city"`
	Domain    string    `json:"domain"`
	Salary    float64   `json:"salary"`
	StartDate time.Time `json:"startDate"`
	EndDate   time.Time `json:"endDate"`
	Available bool      `json:"available"`
}
