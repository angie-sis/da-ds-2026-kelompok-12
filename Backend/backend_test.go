package main

import (
	"archive/zip"
	"bytes"
	"net/url"
	"strings"
	"testing"
)

const sampleCSV = `id_transaksi,tanggal_jual,id_peternak,kecamatan,jumlah_babi,berat_kg,umur_bulan,harga_per_kg_rp,harga_jual_per_ekor_rp,total_pendapatan_rp,populasi_babi_kecamatan_ekor,produksi_babi_bulanan_ekor,jenis_kelamin,kondisi_tubuh
TRX1,2026-02-02,PTN1,Laguboti,1,1,7,100,100,100,1000,100,Jantan,Sehat
`

func TestPrepareCSVMapsAliasesAndDefaults(t *testing.T) {
	records, err := prepareCSV(strings.NewReader(sampleCSV))
	if err != nil {
		t.Fatal(err)
	}
	if len(records) != 1 {
		t.Fatalf("got %d rows, want 1", len(records))
	}
	if got := records[0].value("berat_rata_rata_kg"); got != 1 {
		t.Fatalf("weight = %v, want 1", got)
	}
	if records[0].Channel != "Belum tersedia" || records[0].Regency != "Kabupaten Toba" {
		t.Fatalf("defaults not applied: channel=%q regency=%q", records[0].Channel, records[0].Regency)
	}
}

func TestPrepareCSVRejectsDuplicateTransactionID(t *testing.T) {
	input := sampleCSV + "TRX1,2026-02-03,PTN2,Laguboti,1,1,7,100,100,100,1000,100,Jantan,Sehat\n"
	if _, err := prepareCSV(strings.NewReader(input)); err == nil || err.Error() != "id_transaksi wajib terisi dan unik." {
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
		numbers["harga_per_kg_rp"] = &price
		numbers["berat_rata_rata_kg"] = &weight
		numbers["jumlah_babi"] = &pigs
		return Record{ID: id, Date: date, Numbers: numbers}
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

func TestExcelExportCreatesWorkbook(t *testing.T) {
	records, err := prepareCSV(strings.NewReader(sampleCSV))
	if err != nil {
		t.Fatal(err)
	}
	content, err := excelExport(records)
	if err != nil {
		t.Fatal(err)
	}
	archive, err := zip.NewReader(bytes.NewReader(content), int64(len(content)))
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
