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
	"jumlah_babi", "berat_rata_rata_kg", "umur_rata_rata_bulan",
	"harga_per_kg_rp", "harga_jual_per_ekor_rp", "total_pendapatan_rp",
	"populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_kecamatan_ekor",
}

var requiredColumns = []string{
	"id_transaksi", "tanggal_jual", "id_peternak", "kabupaten", "kecamatan",
	"jalur_penjualan", "jenis_pembeli", "id_pembeli", "jumlah_babi",
	"berat_rata_rata_kg", "umur_rata_rata_bulan", "harga_per_kg_rp",
	"harga_jual_per_ekor_rp", "total_pendapatan_rp",
	"populasi_babi_kecamatan_ekor", "produksi_babi_bulanan_kecamatan_ekor",
	"jenis_kelamin_dominan", "kondisi_tubuh_dominan",
}

var csvColumns = []string{
	"id_transaksi", "tanggal_jual", "id_peternak", "id_pembeli", "kabupaten",
	"kecamatan", "jalur_penjualan", "jenis_pembeli", "jumlah_babi",
	"berat_rata_rata_kg", "umur_rata_rata_bulan", "jenis_kelamin_dominan",
	"kondisi_tubuh_dominan", "harga_per_kg_rp", "harga_jual_per_ekor_rp",
	"total_pendapatan_rp", "populasi_babi_kecamatan_ekor",
	"produksi_babi_bulanan_kecamatan_ekor",
}

var aliases = map[string]string{
	"berat_kg":                   "berat_rata_rata_kg",
	"umur_bulan":                 "umur_rata_rata_bulan",
	"jenis_kelamin":              "jenis_kelamin_dominan",
	"kondisi_tubuh":              "kondisi_tubuh_dominan",
	"produksi_babi_bulanan_ekor": "produksi_babi_bulanan_kecamatan_ekor",
	"id_toke":                    "id_pembeli",
}

var requiredNumeric = map[string]bool{
	"jumlah_babi": true, "berat_rata_rata_kg": true,
	"umur_rata_rata_bulan": true, "harga_per_kg_rp": true,
	"harga_jual_per_ekor_rp": true, "total_pendapatan_rp": true,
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
		"id_transaksi": r.ID, "tanggal_jual": r.Date.Format("2006-01-02"),
		"id_peternak": nullableString(r.FarmerID), "id_pembeli": nullableString(r.BuyerID),
		"kabupaten": nullableString(r.Regency), "kecamatan": nullableString(r.Region),
		"jalur_penjualan": nullableString(r.Channel), "jenis_pembeli": nullableString(r.BuyerType),
		"jenis_kelamin_dominan": nullableString(r.Gender), "kondisi_tubuh_dominan": nullableString(r.BodyCondition),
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
	for _, layout := range []string{
		"2006-01-02", time.RFC3339, "2006-01-02 15:04:05",
		"1/2/2006", "02/01/2006",
	} {
		if date, err := time.Parse(layout, value); err == nil {
			return date, nil
		}
	}
	return time.Time{}, errors.New("invalid date")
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
	for old, current := range aliases {
		if _, exists := headers[current]; !exists {
			if oldIndex, found := headers[old]; found {
				headers[current] = oldIndex
			}
		}
	}
	defaults := map[string]string{
		"jalur_penjualan": "Belum tersedia", "jenis_pembeli": "Belum tersedia",
		"id_pembeli": "Belum tersedia", "jenis_kelamin_dominan": "Belum tersedia",
		"kondisi_tubuh_dominan": "Belum tersedia", "kabupaten": "Kabupaten Toba",
	}
	for key := range defaults {
		if _, exists := headers[key]; !exists {
			headers[key] = -1
		}
	}
	missing := make([]string, 0)
	for _, column := range requiredColumns {
		if _, exists := headers[column]; !exists {
			missing = append(missing, column)
		}
	}
	if len(missing) > 0 {
		return nil, fmt.Errorf("Kolom wajib tidak ditemukan: %s", strings.Join(missing, ", "))
	}
	get := func(row []string, column string) string {
		index := headers[column]
		if index < 0 {
			return ""
		}
		return strings.TrimSpace(row[index])
	}

	result := make([]Record, 0, len(rows)-1)
	seen := make(map[string]bool, len(rows)-1)
	for rowIndex, row := range rows[1:] {
		if len(row) != len(rows[0]) {
			return nil, fmt.Errorf("CSV tidak valid pada baris %d.", rowIndex+2)
		}
		date, err := parseDate(get(row, "tanggal_jual"))
		if err != nil {
			return nil, errors.New("Ada tanggal_jual yang tidak valid.")
		}
		record := Record{
			ID: get(row, "id_transaksi"), Date: date, FarmerID: get(row, "id_peternak"),
			BuyerID: get(row, "id_pembeli"), Regency: get(row, "kabupaten"),
			Region: get(row, "kecamatan"), Channel: get(row, "jalur_penjualan"),
			BuyerType: get(row, "jenis_pembeli"), Gender: get(row, "jenis_kelamin_dominan"),
			BodyCondition: get(row, "kondisi_tubuh_dominan"),
			Numbers:       make(map[string]*float64, len(numericColumns)),
		}
		for column, fallback := range defaults {
			if value := get(row, column); value == "" {
				switch column {
				case "jalur_penjualan":
					record.Channel = fallback
				case "jenis_pembeli":
					record.BuyerType = fallback
				case "id_pembeli":
					record.BuyerID = fallback
				case "jenis_kelamin_dominan":
					record.Gender = fallback
				case "kondisi_tubuh_dominan":
					record.BodyCondition = fallback
				case "kabupaten":
					record.Regency = fallback
				}
			}
		}
		if record.ID == "" || seen[record.ID] {
			return nil, errors.New("id_transaksi wajib terisi dan unik.")
		}
		seen[record.ID] = true
		for _, column := range []string{"id_peternak", "kabupaten", "kecamatan"} {
			if headers[column] >= 0 && get(row, column) == "" {
				record.Missing++
			}
		}
		for _, column := range numericColumns {
			value := get(row, column)
			if value == "" {
				if requiredNumeric[column] {
					return nil, errors.New("Ada nilai numerik transaksi kosong atau tidak valid.")
				}
				record.Numbers[column] = nil
				record.Missing++
				continue
			}
			number, parseErr := strconv.ParseFloat(value, 64)
			if parseErr != nil || math.IsNaN(number) || math.IsInf(number, 0) {
				if requiredNumeric[column] {
					return nil, errors.New("Ada nilai numerik transaksi kosong atau tidak valid.")
				}
				record.Numbers[column] = nil
				record.Missing++
				continue
			}
			record.Numbers[column] = &number
		}
		if record.value("berat_rata_rata_kg") <= 0 || record.value("harga_per_kg_rp") <= 0 {
			return nil, errors.New("Berat dan harga per kg harus lebih besar dari nol.")
		}
		result = append(result, record)
	}
	return result, nil
}

func loadDataset(root string) ([]Record, error) {
	path := filepath.Join(root, "data_transaksi_farmscope_revisi.csv")
	if active := filepath.Join(root, "data", "active_dataset.csv"); fileExists(active) {
		path = active
	}
	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("gagal membuka dataset %s: %w", path, err)
	}
	defer file.Close()
	return prepareCSV(file)
}

func fileExists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func saveDataset(root string, records []Record) error {
	directory := filepath.Join(root, "data")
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
	return os.Rename(tempPath, filepath.Join(directory, "active_dataset.csv"))
}

func (r Record) csvValues() []string {
	values := make([]string, 0, len(csvColumns))
	for _, column := range csvColumns {
		switch column {
		case "id_transaksi":
			values = append(values, r.ID)
		case "tanggal_jual":
			values = append(values, r.Date.Format("2006-01-02"))
		case "id_peternak":
			values = append(values, r.FarmerID)
		case "id_pembeli":
			values = append(values, r.BuyerID)
		case "kabupaten":
			values = append(values, r.Regency)
		case "kecamatan":
			values = append(values, r.Region)
		case "jalur_penjualan":
			values = append(values, r.Channel)
		case "jenis_pembeli":
			values = append(values, r.BuyerType)
		case "jenis_kelamin_dominan":
			values = append(values, r.Gender)
		case "kondisi_tubuh_dominan":
			values = append(values, r.BodyCondition)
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
