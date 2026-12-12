package main

import (
	"encoding/csv"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

var numericColumns = []string{
	"jumlah_ternak",
	"umur_ternak(bulan)",
	"total_berat_kg",
	"berat_rata_rata_kg",
	"harga_jual_per_ekor",
	"total_penjualan",
	"harga_jual_per_kg",
}

var requiredColumns = []string{
	"id_transaksi",
	"tanggal_penjualan",
	"id_peternakan",
	"kabupaten",
	"kecamatan",
	"jenis_pembeli",
	"jumlah_ternak",
	"umur_ternak(bulan)",
	"jenis_kelamin",
	"ras_ternak",
	"total_berat_kg",
	"berat_rata_rata_kg",
	"kategori_berat",
	"harga_jual_per_ekor",
	"total_penjualan",
	"harga_jual_per_kg",
	"faktor_perubahan_harga",
}

var csvColumns = []string{
	"id_transaksi", "tanggal_penjualan", "id_peternakan", "kabupaten",
	"kecamatan", "jenis_pembeli", "jumlah_ternak", "umur_ternak(bulan)", "jenis_kelamin",
	"ras_ternak", "total_berat_kg", "berat_rata_rata_kg", "kategori_berat",
	"harga_jual_per_ekor", "total_penjualan", "harga_jual_per_kg", "faktor_perubahan_harga",
}

var requiredNumeric = map[string]bool{
	"jumlah_ternak": true, "total_berat_kg": true, "berat_rata_rata_kg": true,
	"harga_jual_per_ekor": true, "total_penjualan": true, "harga_jual_per_kg": true,
}

type Record struct {
	ID            string
	Date          time.Time
	FarmerID      string
	BuyerID       string
	Regency       string
	Region        string
	Channel       string
	BuyerType     string
	Gender        string
	BodyCondition string
	Breed         string
	Category      string
	PriceFactor   string
	Missing       int
	Numbers       map[string]*float64
}

func (r Record) value(name string) float64 {
	if v := r.Numbers[name]; v != nil {
		return *v
	}
	return 0
}

func (r Record) json() map[string]any {
	result := map[string]any{
		"id_transaksi":           r.ID,
		"tanggal_penjualan":      r.Date.Format("2006-01-02"),
		"id_peternakan":          nullableString(r.FarmerID),
		"kabupaten":              nullableString(r.Regency),
		"kecamatan":              nullableString(r.Region),
		"jenis_pembeli":          nullableString(r.BuyerType),
		"jenis_kelamin":          nullableString(r.Gender),
		"ras_ternak":             nullableString(r.Breed),
		"kategori_berat":         nullableString(r.Category),
		"faktor_perubahan_harga": nullableString(r.PriceFactor),
	}

	for _, column := range numericColumns {
		if value := r.Numbers[column]; value != nil {
			result[column] = *value
		} else {
			result[column] = nil
		}
	}
	return result
}

func nullableString(value string) any {
	if value == "" {
		return nil
	}
	return value
}

func parseDate(value string) (time.Time, error) {
	value = strings.TrimSpace(value)

	layouts := []string{
		"02/01/2006", "2/1/2006", "02/1/2006", "2/01/2006",
		"2006-01-02", "2006-01-02 15:04:05",
		time.RFC3339,
	}

	for _, layout := range layouts {
		date, err := time.Parse(layout, value)
		if err == nil {
			return date, nil
		}
	}

	return time.Time{}, errors.New("format tanggal tidak valid")
}

func prepareCSV(reader io.Reader) ([]Record, error) {
	csvReader := csv.NewReader(reader)
	rows, err := csvReader.ReadAll()
	if err != nil {
		return nil, fmt.Errorf("CSV tidak valid: %w", err)
	}
	if len(rows) < 2 {
		return nil, errors.New("File dataset tidak boleh kosong.")
	}
	headers := make(map[string]int, len(rows[0]))
	for index, header := range rows[0] {
		header = strings.TrimPrefix(strings.TrimSpace(header), "\ufeff")
		headers[header] = index
	}

	var missingColumns []string

	for _, column := range requiredColumns {
		if _, exists := headers[column]; !exists {
			missingColumns = append(missingColumns, column)
		}
	}

	if len(missingColumns) > 0 {
		return nil, fmt.Errorf(
			"Kolom wajib tidak ditemukan: %s",
			strings.Join(missingColumns, ", "),
		)
	}

	get := func(row []string, column string) string {
		index, exists := headers[column]
		if !exists || index >= len(row) {
			return ""
		}
		return strings.TrimSpace(row[index])
	}

	result := make([]Record, 0, len(rows)-1)
	seen := make(map[string]bool, len(rows)-1)

	for rowIndex, row := range rows[1:] {
		if len(row) != len(rows[0]) {
			return nil, fmt.Errorf(
				"Jumlah kolom tidak sesuai pada baris %d.",
				rowIndex+2,
			)
		}

		dateValue := get(row, "tanggal_penjualan")
		date, err := parseDate(dateValue)
		if err != nil {
			return nil, fmt.Errorf(
				"Tanggal tidak valid pada baris CSV %d: %q",
				rowIndex+2,
				dateValue,
			)
		}

		record := Record{
			ID:          get(row, "id_transaksi"),
			Date:        date,
			FarmerID:    get(row, "id_peternakan"),
			Regency:     get(row, "kabupaten"),
			Region:      get(row, "kecamatan"),
			BuyerType:   get(row, "jenis_pembeli"),
			Gender:      get(row, "jenis_kelamin"),
			Breed:       get(row, "ras_ternak"),
			Category:    get(row, "kategori_berat"),
			PriceFactor: get(row, "faktor_perubahan_harga"),
			Numbers:     make(map[string]*float64, len(numericColumns)),
		}

		if record.ID == "" || seen[record.ID] {
			return nil, errors.New("id_transaksi wajib terisi dan unik.")
		}
		seen[record.ID] = true

		stringColumns := []string{
			"id_peternakan",
			"kabupaten",
			"kecamatan",
			"jenis_pembeli",
			"jenis_kelamin",
			"ras_ternak",
			"kategori_berat",
			"faktor_perubahan_harga",
		}

		for _, column := range stringColumns {
			if get(row, column) == "" {
				record.Missing++
			}
		}

		for _, column := range numericColumns {
			value := get(row, column)
			if value == "" {
				if requiredNumeric[column] {
					return nil, fmt.Errorf(
						"Nilai %s kosong pada baris %d.",
						column,
						rowIndex+2,
					)
				}

				record.Numbers[column] = nil
				record.Missing++
				continue
			}

			number, parseErr := strconv.ParseFloat(value, 64)
			if parseErr != nil ||
				math.IsNaN(number) ||
				math.IsInf(number, 0) {

				if requiredNumeric[column] {
					return nil, fmt.Errorf(
						"Nilai %s tidak valid pada baris %d.",
						column,
						rowIndex+2,
					)
				}

				record.Numbers[column] = nil
				record.Missing++
				continue
			}
			record.Numbers[column] = &number
		}

		if record.value("berat_rata_rata_kg") <= 0 {
			return nil, fmt.Errorf(
				"Berat rata-rata harus lebih besar dari nol pada baris %d.",
				rowIndex+2,
			)
		}

		if record.value("harga_jual_per_kg") <= 0 {
			return nil, fmt.Errorf(
				"Harga jual per kg harus lebih besar dari nol pada baris %d.",
				rowIndex+2,
			)
		}

		result = append(result, record)
	}

	return result, nil
}

func loadDataset(root string) ([]Record, error) {
	path := filepath.Join(
		root,
		"data",
		"preprocessed",
		"active_dataset.csv",
	)

	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf(
			"gagal membuka dataset %s: %w",
			path,
			err,
		)
	}
	defer file.Close()

	return prepareCSV(file)
}

func fileExists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func saveDataset(root string, records []Record) error {
	directory := filepath.Join(
		root,
		"data",
		"preprocessed",
	)

	if err := os.MkdirAll(directory, 0755); err != nil {
		return err
	}

	file, err := os.CreateTemp(directory, "active_dataset-*.tmp")
	if err != nil {
		return err
	}

	tempPath := file.Name()
	defer os.Remove(tempPath)
	writer := csv.NewWriter(file)

	if err := writer.Write(csvColumns); err != nil {
		file.Close()
		return err
	}

	for _, record := range records {
		values := record.csvValues()
		if err := writer.Write(values); err != nil {
			file.Close()
			return err
		}
	}

	writer.Flush()
	if err := writer.Error(); err != nil {
		file.Close()
		return err
	}

	if err := file.Close(); err != nil {
		return err
	}

	destination := filepath.Join(
		directory,
		"active_dataset.csv",
	)

	return os.Rename(tempPath, destination)
}

func (r Record) csvValues() []string {
	values := make([]string, 0, len(csvColumns))
	for _, column := range csvColumns {
		switch column {
		case "id_transaksi":
			values = append(values, r.ID)
		case "tanggal_penjualan":
			values = append(values, r.Date.Format("02/01/2006"))
		case "id_peternakan":
			values = append(values, r.FarmerID)
		case "kabupaten":
			values = append(values, r.Regency)
		case "kecamatan":
			values = append(values, r.Region)
		case "jenis_pembeli":
			values = append(values, r.BuyerType)
		case "jenis_kelamin":
			values = append(values, r.Gender)
		case "ras_ternak":
			values = append(values, r.Breed)
		case "kategori_berat":
			values = append(values, r.Category)
		case "faktor_perubahan_harga":
			values = append(values, r.PriceFactor)

		default:
			if value := r.Numbers[column]; value != nil {
				values = append(values, strconv.FormatFloat(*value, 'f', -1, 64))
			} else {
				values = append(values, "")
			}
		}
	}
	return values
}
