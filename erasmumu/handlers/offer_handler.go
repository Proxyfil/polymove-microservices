package handlers

import (
	"context"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"time"

	"erasmumu/database"
	"erasmumu/models"

	"github.com/gin-gonic/gin"
	amqp "github.com/rabbitmq/amqp091-go"
	"go.mongodb.org/mongo-driver/bson"
	"go.mongodb.org/mongo-driver/bson/primitive"
)

type OfferCreatedEvent struct {
	OfferID   string  `json:"offerId"`
	Title     string  `json:"title"`
	City      string  `json:"city"`
	Domain    string  `json:"domain"`
	Salary    float64 `json:"salary"`
	CreatedAt string  `json:"createdAt"`
}

func publishOfferCreatedEvent(offer models.Offer) error {
	rabbitmqURL := os.Getenv("RABBITMQ_URL")
	if rabbitmqURL == "" {
		rabbitmqURL = "amqp://guest:guest@rabbitmq:5672"
	}

	exchangeName := os.Getenv("OFFER_CREATED_EXCHANGE")
	if exchangeName == "" {
		exchangeName = "offer.created"
	}

	connection, err := amqp.Dial(rabbitmqURL)
	if err != nil {
		return err
	}
	defer connection.Close()

	channel, err := connection.Channel()
	if err != nil {
		return err
	}
	defer channel.Close()

	err = channel.ExchangeDeclare(
		exchangeName,
		"fanout",
		true,
		false,
		false,
		false,
		nil,
	)
	if err != nil {
		return err
	}

	payload := OfferCreatedEvent{
		OfferID:   offer.ID.Hex(),
		Title:     offer.Title,
		City:      offer.City,
		Domain:    offer.Domain,
		Salary:    offer.Salary,
		CreatedAt: time.Now().UTC().Format(time.RFC3339),
	}

	body, err := json.Marshal(payload)
	if err != nil {
		return err
	}

	return channel.Publish(
		exchangeName,
		"",
		false,
		false,
		amqp.Publishing{
			ContentType:  "application/json",
			DeliveryMode: amqp.Persistent,
			Body:         body,
		},
	)
}

// CreateOffer creates a new offer
func CreateOffer(c *gin.Context) {
	var request models.CreateOfferRequest

	if err := c.ShouldBindJSON(&request); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	offer := models.Offer{
		ID:        primitive.NewObjectID(),
		Title:     request.Title,
		Link:      request.Link,
		City:      request.City,
		Domain:    request.Domain,
		Salary:    request.Salary,
		StartDate: request.StartDate,
		EndDate:   request.EndDate,
		Available: request.Available,
	}

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	_, err := database.OffersCollection.InsertOne(ctx, offer)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to create offer"})
		return
	}

	if err := publishOfferCreatedEvent(offer); err != nil {
		log.Printf("Warning: failed to publish offer.created for offer %s: %v", offer.ID.Hex(), err)
	}

	c.JSON(http.StatusCreated, offer)
}

// GetOffers retrieves offers with optional filters
func GetOffers(c *gin.Context) {
	domain := c.Query("domain")
	city := c.Query("city")
	id := c.Param("id")

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	// If ID is provided, get specific offer
	if id != "" {
		objectID, err := primitive.ObjectIDFromHex(id)
		if err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": "Invalid ID format"})
			return
		}

		var offer models.Offer
		filter := bson.M{"_id": objectID, "available": true}
		err = database.OffersCollection.FindOne(ctx, filter).Decode(&offer)
		if err != nil {
			c.JSON(http.StatusNotFound, gin.H{"error": "Offer not found"})
			return
		}

		c.JSON(http.StatusOK, offer)
		return
	}

	// Build filter
	filter := bson.M{"available": true}
	if domain != "" {
		filter["domain"] = domain
	}
	if city != "" {
		filter["city"] = city
	}

	cursor, err := database.OffersCollection.Find(ctx, filter)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to retrieve offers"})
		return
	}
	defer cursor.Close(ctx)

	var offers []models.Offer
	if err = cursor.All(ctx, &offers); err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to decode offers"})
		return
	}

	if offers == nil {
		offers = []models.Offer{}
	}

	c.JSON(http.StatusOK, offers)
}

// UpdateOffer updates an existing offer
func UpdateOffer(c *gin.Context) {
	id := c.Param("id")
	objectID, err := primitive.ObjectIDFromHex(id)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "Invalid ID format"})
		return
	}

	var request models.UpdateOfferRequest
	if err := c.ShouldBindJSON(&request); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	// Build update document
	update := bson.M{"$set": bson.M{}}
	if request.Title != "" {
		update["$set"].(bson.M)["title"] = request.Title
	}
	if request.Link != "" {
		update["$set"].(bson.M)["link"] = request.Link
	}
	if request.City != "" {
		update["$set"].(bson.M)["city"] = request.City
	}
	if request.Domain != "" {
		update["$set"].(bson.M)["domain"] = request.Domain
	}
	if request.Salary != 0 {
		update["$set"].(bson.M)["salary"] = request.Salary
	}
	if !request.StartDate.IsZero() {
		update["$set"].(bson.M)["startDate"] = request.StartDate
	}
	if !request.EndDate.IsZero() {
		update["$set"].(bson.M)["endDate"] = request.EndDate
	}
	// Always update available field
	update["$set"].(bson.M)["available"] = request.Available

	result, err := database.OffersCollection.UpdateOne(
		ctx,
		bson.M{"_id": objectID},
		update,
	)

	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to update offer"})
		return
	}

	if result.MatchedCount == 0 {
		c.JSON(http.StatusNotFound, gin.H{"error": "Offer not found"})
		return
	}

	// Retrieve updated offer
	var updatedOffer models.Offer
	err = database.OffersCollection.FindOne(ctx, bson.M{"_id": objectID}).Decode(&updatedOffer)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to retrieve updated offer"})
		return
	}

	c.JSON(http.StatusOK, updatedOffer)
}

// DeleteOffer removes an offer
func DeleteOffer(c *gin.Context) {
	id := c.Param("id")
	objectID, err := primitive.ObjectIDFromHex(id)
	if err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": "Invalid ID format"})
		return
	}

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	result, err := database.OffersCollection.DeleteOne(ctx, bson.M{"_id": objectID})
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "Failed to delete offer"})
		return
	}

	if result.DeletedCount == 0 {
		c.JSON(http.StatusNotFound, gin.H{"error": "Offer not found"})
		return
	}

	c.JSON(http.StatusOK, gin.H{"message": "Offer deleted successfully"})
}
