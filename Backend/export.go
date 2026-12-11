package main

import (
	"archive/zip"
	"bytes"
	"encoding/csv"
	"encoding/xml"
	"fmt"
	"strconv"
	"strings"
)

func csvExport(records []Record) ([]byte, error) {
	var output bytes.Buffer
	writer := csv.NewWriter(&output)
	if err := writer.Write(csvColumns); err != nil {
		return nil, err
	}
	for _, record := range records {
		if err := writer.Write(record.csvValues()); err != nil {
			return nil, err
		}
	}
	writer.Flush()
	if err := writer.Error(); err != nil {
		return nil, err
	}
	return output.Bytes(), nil
}

func excelExport(records []Record) ([]byte, error) {
	var output bytes.Buffer
	archive := zip.NewWriter(&output)
	files := map[string]string{
		"[Content_Types].xml":        `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>`,
		"_rels/.rels":                `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`,
		"xl/workbook.xml":            `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="FarmScope" sheetId="1" r:id="rId1"/></sheets></workbook>`,
		"xl/_rels/workbook.xml.rels": `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`,
		"xl/worksheets/sheet1.xml":   spreadsheetXML(records),
	}
	for name, content := range files {
		file, err := archive.Create(name)
		if err != nil {
			archive.Close()
			return nil, err
		}
		if _, err := file.Write([]byte(content)); err != nil {
			archive.Close()
			return nil, err
		}
	}
	if err := archive.Close(); err != nil {
		return nil, err
	}
	return output.Bytes(), nil
}

func spreadsheetXML(records []Record) string {
	var output strings.Builder
	fmt.Fprintf(&output, `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:%s%d"/><sheetData>`, columnName(len(csvColumns)), len(records)+1)
	writeRow := func(rowNumber int, values []string) {
		fmt.Fprintf(&output, `<row r="%d">`, rowNumber)
		for column, value := range values {
			reference := columnName(column+1) + strconv.Itoa(rowNumber)
			if rowNumber > 1 && isNumericColumn(csvColumns[column]) && value != "" {
				fmt.Fprintf(&output, `<c r="%s" t="n"><v>%s</v></c>`, reference, value)
			} else {
				output.WriteString(`<c r="` + reference + `" t="inlineStr"><is><t>`)
				_ = xml.EscapeText(&output, []byte(value))
				output.WriteString(`</t></is></c>`)
			}
		}
		output.WriteString(`</row>`)
	}
	writeRow(1, csvColumns)
	for index, record := range records {
		writeRow(index+2, record.csvValues())
	}
	output.WriteString(`</sheetData></worksheet>`)
	return output.String()
}

func isNumericColumn(column string) bool {
	for _, numeric := range numericColumns {
		if column == numeric {
			return true
		}
	}
	return false
}

func columnName(number int) string {
	var name string
	for number > 0 {
		number--
		name = string(rune('A'+number%26)) + name
		number /= 26
	}
	return name
}
