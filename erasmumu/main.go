package main

import (
	"erasmumu/database"
	"erasmumu/handlers"
	"log"
	"os"

	"github.com/gin-gonic/gin"
)

func main() {
	// Get MongoDB URI from environment variable or use default
	mongoURI := os.Getenv("MONGODB_URI")
	if mongoURI == "" {
		mongoURI = "mongodb://mongodb:27017"
	}

	// Connect to MongoDB
	err := database.ConnectMongoDB(mongoURI)
	if err != nil {
		log.Fatal("Failed to connect to MongoDB:", err)
	}
	defer database.DisconnectMongoDB()

	// Create Gin router
	router := gin.Default()

	// Health check endpoint
	router.GET("/health", func(c *gin.Context) {
		c.JSON(200, gin.H{"status": "healthy"})
	})

	// Offer routes
	router.POST("/offer", handlers.CreateOffer)
	router.GET("/offer/:id", handlers.GetOffers)
	router.GET("/offer", handlers.GetOffers)
	router.GET("/offers", handlers.GetOffers) // Plural alias for API gateway
	router.PUT("/offer/:id", handlers.UpdateOffer)
	router.DELETE("/offer/:id", handlers.DeleteOffer)

	// Start server
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	log.Printf("Starting Erasmumu service on port %s", port)
	if err := router.Run(":" + port); err != nil {
		log.Fatal("Failed to start server:", err)
	}
}
