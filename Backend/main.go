package main

import (
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/gin-gonic/gin"
)

type dataset struct {
	mu      sync.RWMutex
	records []Record
}

func (d *dataset) snapshot() []Record {
	d.mu.RLock()
	defer d.mu.RUnlock()
	return append([]Record(nil), d.records...)
}

func (d *dataset) replace(records []Record) {
	d.mu.Lock()
	defer d.mu.Unlock()
	d.records = records
}


func projectRoot() (string, error) {
	if envDir := os.Getenv("FARMSCOPE_DATA_DIR"); envDir != "" {
		root, err := filepath.Abs(envDir)
		if err != nil {
			return "", err}

		activeDataset := filepath.Join(
			root,
			"data",
			"preprocessed",
			"active_dataset.csv",)

		if _, err := os.Stat(activeDataset); err == nil {
			return root, nil}

		return "", fmt.Errorf(
			"dataset tidak ditemukan: %s",
			activeDataset,)
	}

	currentDir, err := os.Getwd()
	if err != nil {
		return "", err
	}

	for {
		activeDataset := filepath.Join(
			currentDir,
			"data",
			"preprocessed",
			"active_dataset.csv",)

		if _, err := os.Stat(activeDataset); err == nil {
			return currentDir, nil}
		parentDir := filepath.Dir(currentDir)
		if parentDir == currentDir {
			break}

		currentDir = parentDir
	}
	return "", fmt.Errorf(
		"root project tidak ditemukan: data/preprocessed/active_dataset.csv",
	)
}


func cors() gin.HandlerFunc {
	origins := strings.Split(os.Getenv("FARMSCOPE_WEB_ORIGINS"), ",")
	if len(origins) == 1 && origins[0] == "" {
		origins = []string{"http://127.0.0.1:5000", "http://localhost:5000"}
	}
	allowedOrigins := make(map[string]bool, len(origins))
	for _, origin := range origins {
		allowedOrigins[strings.TrimSpace(origin)] = true
	}
	return func(c *gin.Context) {
		origin := c.GetHeader("Origin")
		if allowedOrigins[origin] {
			c.Header("Access-Control-Allow-Origin", origin)
			c.Header("Vary", "Origin")
			c.Header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
			c.Header("Access-Control-Allow-Headers", "Content-Type")
		}
		if c.Request.Method == http.MethodOptions {
			c.AbortWithStatus(http.StatusNoContent)
			return
		}
		c.Next()
	}
}

func main() {
	root, err := projectRoot()
	if err != nil {
		log.Fatal(err)
	}
	records, err := loadDataset(root)
	if err != nil {
		log.Fatal(err)
	}
	data := &dataset{records: records}

	modelURL := os.Getenv("FARMSCOPE_MODEL_URL")
	if modelURL == "" {
		modelURL = "http://127.0.0.1:5000"
	}
	modelTarget, err := url.Parse(modelURL)
	if err != nil {
		log.Fatalf("FARMSCOPE_MODEL_URL tidak valid: %v", err)
	}
	modelProxy := httputil.NewSingleHostReverseProxy(modelTarget)
	modelProxy.ErrorHandler = func(writer http.ResponseWriter, request *http.Request, proxyErr error) {
		log.Printf("layanan model Python tidak tersedia: %v", proxyErr)
		writer.Header().Set("Content-Type", "application/json")
		writer.WriteHeader(http.StatusBadGateway)
		_, _ = io.WriteString(writer, `{"error":"Layanan model Python tidak tersedia."}`)
	}

	router := gin.Default()
	if err := router.SetTrustedProxies(nil); err != nil {
		log.Fatalf("gagal mengatur proxy tepercaya: %v", err)
	}
	router.Use(cors())
	router.GET("/", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"success": true, "service": "FarmScope API", "status": "Running"})
	})
	router.GET("/api/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"success": true, "message": "API dalam kondisi normal", "status": "Healthy", "time": time.Now().Format(time.RFC3339)})
	})
	router.GET("/api/info", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"application": "FarmScope", "backend": "Golang", "framework": "Gin", "port": 8080, "version": "1.0.0"})
	})
	router.GET("/api/summary", func(c *gin.Context) {
		c.JSON(http.StatusOK, summary(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/price-trends", func(c *gin.Context) {
		c.JSON(http.StatusOK, priceTrends(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/regional-analysis", func(c *gin.Context) {
		c.JSON(http.StatusOK, regional(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/regional-comparison", func(c *gin.Context) {
		query := c.Request.URL.Query()
		_, hasFirstRegion := query["wilayah1"]
		_, hasSecondRegion := query["wilayah2"]
		if hasFirstRegion || hasSecondRegion {
			result := populationComparison(data.snapshot(), query)
			if _, failed := result["error"]; failed {
				c.JSON(http.StatusBadRequest, result)
				return
			}
			c.JSON(http.StatusOK, result)
			return
		}
		c.JSON(http.StatusOK, categoryComparison(data.snapshot(), query))
	})
	router.GET("/api/sales-channels", func(c *gin.Context) {
		c.JSON(http.StatusOK, salesChannels(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/market-tokes", func(c *gin.Context) {
		c.JSON(http.StatusOK, salesChannels(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/sales", func(c *gin.Context) {
		rows := filtered(data.snapshot(), c.Request.URL.Query())
		sortRecords(rows)
		result := make([]map[string]any, 0, len(rows))
		for _, row := range rows {
			result = append(result, row.json())
		}
		c.JSON(http.StatusOK, gin.H{"rows": result, "total": len(result)})
	})
	router.GET("/api/animal-categories", func(c *gin.Context) {
		c.JSON(http.StatusOK, animalCategories(data.snapshot(), c.Request.URL.Query()))
	})
	router.GET("/api/data-quality", func(c *gin.Context) {
		c.JSON(http.StatusOK, dataQuality(data.snapshot()))
	})
	router.GET("/api/dataset-info", func(c *gin.Context) {
		source := "Dataset awal"
		if fileExists(filepath.Join(root, "data", "preprocessed", "active_dataset.csv")) {
			source = "Dataset aktif"
		}
		c.JSON(http.StatusOK, gin.H{"rows": len(data.snapshot()), "source": source})
	})
	router.POST("/api/upload", func(c *gin.Context) {
		c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 10*1024*1024)
		file, header, uploadErr := c.Request.FormFile("file")
		if uploadErr != nil {
			var maxBytesErr *http.MaxBytesError
			if errors.As(uploadErr, &maxBytesErr) {
				c.JSON(http.StatusRequestEntityTooLarge, gin.H{"error": "Ukuran upload maksimal 10 MB."})
				return
			}
			c.JSON(http.StatusBadRequest, gin.H{"error": "Pilih file CSV terlebih dahulu."})
			return
		}
		defer file.Close()
		if !strings.HasSuffix(strings.ToLower(header.Filename), ".csv") {
			c.JSON(http.StatusBadRequest, gin.H{"error": "Format file harus CSV."})
			return
		}
		candidate, parseErr := prepareCSV(file)
		if parseErr != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": parseErr.Error()})
			return
		}
		modelPath := filepath.Join(root, "models", "price_model.pkl")
		if removeErr := os.Remove(modelPath); removeErr != nil && !errors.Is(removeErr, os.ErrNotExist) {
			log.Printf("gagal menghapus model prediksi lama: %v", removeErr)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Dataset tidak diaktifkan karena model prediksi lama gagal dihapus."})
			return
		}
		if saveErr := saveDataset(root, candidate); saveErr != nil {
			log.Printf("gagal menyimpan dataset aktif: %v", saveErr)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Gagal menyimpan dataset aktif."})
			return
		}
		data.replace(candidate)
		c.JSON(http.StatusOK, gin.H{"message": "Dataset berhasil diaktifkan.", "rows": len(candidate)})
	})
	router.GET("/api/export/csv", func(c *gin.Context) {
		rows := filtered(data.snapshot(), c.Request.URL.Query())
		content, exportErr := csvExport(rows)
		if exportErr != nil {
			log.Printf("gagal membuat ekspor CSV: %v", exportErr)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Gagal membuat file CSV."})
			return
		}
		c.Header("Content-Disposition", `attachment; filename="farmscope_transaksi.csv"`)
		c.Data(http.StatusOK, "text/csv; charset=utf-8", content)
	})
	router.GET("/api/export/excel", func(c *gin.Context) {
		rows := filtered(data.snapshot(), c.Request.URL.Query())
		content, exportErr := excelExport(rows)
		if exportErr != nil {
			log.Printf("gagal membuat ekspor Excel: %v", exportErr)
			c.JSON(http.StatusInternalServerError, gin.H{"error": "Gagal membuat file Excel."})
			return
		}
		c.Header("Content-Disposition", `attachment; filename="farmscope_transaksi.xlsx"`)
		c.Data(http.StatusOK, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", content)
	})
	router.GET("/api/prediction-metrics", func(c *gin.Context) {
		modelProxy.ServeHTTP(c.Writer, c.Request)
	})
	router.POST("/api/predict", func(c *gin.Context) {
		modelProxy.ServeHTTP(c.Writer, c.Request)
	})

	address := os.Getenv("FARMSCOPE_API_ADDR")
	if address == "" {
		address = "127.0.0.1:8080"
	}
	if err := router.Run(address); err != nil {
		log.Fatal(fmt.Errorf("gagal menjalankan Go API: %w", err))
	}
}

func sortRecords(records []Record) {
	sort.SliceStable(records, func(i, j int) bool { return records[i].Date.Before(records[j].Date) })
}
