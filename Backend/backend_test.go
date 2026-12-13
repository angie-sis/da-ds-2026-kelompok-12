package main

import (
	"archive/zip"
	"bytes"
	"net/url"
	"strings"
	"testing"
)

const sampleCSV = `id_transaksi,tanggal_penjualan,id_peternakan,kabupaten,kecamatan,jenis_pembeli,jumlah_ternak,umur_ternak(bulan),jenis_kelamin,ras_ternak,total_berat_kg,berat_rata_rata_kg,kategori_berat,harga_jual_per_ekor,total_penjualan,harga_jual_per_kg,faktor_perubahan_harga
TRX1,02/02/2026,PTN1,Kabupaten Toba,Laguboti,Toke,1,7,Jantan,Landrace,96,96,Finisher,9600000,9600000,100000,Tidak ada
`

func TestPrepareCSVMapsAliasesAndDefaults(t *testing.T) {
	records, err := prepareCSV(strings.NewReader(sampleCSV))
	if err != nil {
		t.Fatal(err)
	}

	if len(records) != 1 {
		t.Fatalf("got %d rows, want 1", len(records))
	}

	if got := records[0].value("berat_rata_rata_kg"); got != 96 {
		t.Fatalf("weight = %v, want 96", got)
	}

	if records[0].Regency != "Kabupaten Toba" {
		t.Fatalf("regency = %q, want Kabupaten Toba", records[0].Regency)
	}

	if records[0].BuyerType != "Toke" {
		t.Fatalf("buyer type = %q, want Toke", records[0].BuyerType)
	}
}

func TestPrepareCSVRejectsDuplicateTransactionID(t *testing.T) {
	input := sampleCSV +
		"TRX1,03/02/2026,PTN2,Kabupaten Toba,Laguboti,Toke,1,7,Jantan,Landrace,96,96,Finisher,9600000,9600000,100000,Tidak ada\n"

	if _, err := prepareCSV(strings.NewReader(input)); err == nil ||
		err.Error() != "id_transaksi wajib terisi dan unik." {
		t.Fatalf("got error %v, want duplicate transaction validation", err)
	}
}

func TestSaveDatasetReplacesActiveDataset(t *testing.T) {
	records, err := prepareCSV(strings.NewReader(sampleCSV))
	if err != nil {
		t.Fatal(err)
	}

	root := t.TempDir()

	for i := 0; i < 2; i++ {
		if err := saveDataset(root, records); err != nil {
			t.Fatal(err)
		}
	}

	loaded, err := loadDataset(root)
	if err != nil {
		t.Fatal(err)
	}

	if len(loaded) != 1 || loaded[0].ID != "TRX1" {
		t.Fatalf("loaded active dataset = %#v", loaded)
	}
}

func TestPriceTrendsUsesWeightedAverage(t *testing.T) {
	makeRecord := func(id, day string, price, weight, pigs float64) Record {
		date, _ := parseDate(day)

		numbers := map[string]*float64{}

		for _, column := range numericColumns {
			value := 0.0
			numbers[column] = &value
		}

		numbers["harga_jual_per_kg"] = &price
		numbers["berat_rata_rata_kg"] = &weight
		numbers["jumlah_ternak"] = &pigs

		return Record{
			ID:      id,
			Date:    date,
			Numbers: numbers,
		}
	}

	result := priceTrends([]Record{
		makeRecord("a", "2026-02-02", 100, 1, 1),
		makeRecord("b", "2026-02-03", 200, 1, 3),
	}, url.Values{})

	weekly := result["weekly"].(map[string]any)
	average := weekly["average"].([]int64)

	if len(average) != 1 || average[0] != 175 {
		t.Fatalf("weekly average = %v, want [175]", average)
	}
}

func TestPriceTrendsAppliesDateAndBuyerFilters(t *testing.T) {
	makeRecord := func(id, day, buyer string, price float64) Record {
		date, err := parseDate(day)
		if err != nil {
			t.Fatal(err)
		}

		weight := 1.0
		pigs := 1.0

		return Record{
			ID:        id,
			Date:      date,
			BuyerType: buyer,
			Numbers: map[string]*float64{
				"harga_jual_per_kg":  &price,
				"berat_rata_rata_kg": &weight,
				"jumlah_ternak":      &pigs,
			},
		}
	}

	result := priceTrends([]Record{
		makeRecord("jan-toke", "2026-01-15", "Toke", 40000),
		makeRecord("feb-toke", "2026-02-03", "Toke", 45000),
		makeRecord("feb-consumer", "2026-02-10", "Konsumen", 50000),
		makeRecord("mar-toke", "2026-03-02", "Toke", 55000),
	}, url.Values{
		"start":           []string{"2026-02-01"},
		"end":             []string{"2026-02-28"},
		"jalur_penjualan": []string{"Toke"},
	})

	rows := result["rows"].([]map[string]any)
	monthly := result["monthly"].(map[string]any)
	labels := monthly["labels"].([]string)

	if len(rows) != 1 || rows[0]["id_transaksi"] != "feb-toke" {
		t.Fatalf("filtered trend rows = %v, want only feb-toke", rows)
	}

	if len(labels) != 12 || labels[1] != "Feb" {
		t.Fatalf("monthly labels = %v, want 12-month series with Feb at index 1", labels)
	}
}

func TestExcelExportCreatesWorkbook(t *testing.T) {
	records, err := prepareCSV(strings.NewReader(sampleCSV))
	if err != nil {
		t.Fatal(err)
	}

	content, err := excelExport(records)
	if err != nil {
		t.Fatal(err)
	}

	archive, err := zip.NewReader(
		bytes.NewReader(content),
		int64(len(content)),
	)
	if err != nil {
		t.Fatal(err)
	}

	for _, file := range archive.File {
		if file.Name == "xl/worksheets/sheet1.xml" {
			return
		}
	}

	t.Fatal("worksheet missing from exported xlsx")
}
