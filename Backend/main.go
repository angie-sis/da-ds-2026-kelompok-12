
package main

import (
	"net/http"
	"time"

	"github.com/gin-gonic/gin"
)

func main() {
	router := gin.Default()

	// Endpoint utama untuk mengecek backend
	router.GET("/", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{
			"success": true,
			"message": "FarmScope Go Backend berhasil dijalankan!",
			"service": "FarmScope API",
			"status":  "Running",
		})
	})

	// Endpoint health check
	router.GET("/api/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{
			"success": true,
			"message": "API dalam kondisi normal",
			"status":  "Healthy",
			"time":    time.Now().Format(time.RFC3339),
		})
	})

	// Endpoint informasi backend
	router.GET("/api/info", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{
			"application": "FarmScope",
			"backend":     "Golang",
			"framework":   "Gin",
			"port":        8080,
			"version":     "1.0.0",
		})
	})

	// Menjalankan server
	router.Run(":8080")
}
