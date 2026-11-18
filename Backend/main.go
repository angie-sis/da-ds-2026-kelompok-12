package main

import "github.com/gin-gonic/gin"

func main() {
	router := gin.Default()

	router.GET("/", func(c *gin.Context) {
		c.JSON(200, gin.H{
			"message": "Gin berhasil diinstall! niuiwfuie  bW",
		})
	})

	router.Run(":8080")
}