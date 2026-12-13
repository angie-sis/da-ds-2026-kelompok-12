package main

import (
	"math"
	"net/url"
	"sort"
	"strconv"
	"time"
)

var animalCategoryLabels = []string{
	"Prestarter",
	"Starter",
	"Grower",
	"Finisher"}

func filtered(records []Record, query url.Values) []Record {
	start, startErr := parseDate(query.Get("start"))
	end, endErr := parseDate(query.Get("end"))

	hasStart := query.Get("start") != "" && startErr == nil
	hasEnd := query.Get("end") != "" && endErr == nil

	result := make([]Record, 0, len(records))

	for _, record := range records {
		if hasStart && record.Date.Before(start) {
			continue
		}
		if hasEnd && record.Date.After(end) {
			continue
		}

		buyerType := query.Get("jenis_pembeli")
		if buyerType == "" {
			buyerType = query.Get("jalur_penjualan")
		}

		farmerID := query.Get("id_peternakan")
		if farmerID == "" {
			farmerID = query.Get("id_peternak")
		}

		gender := query.Get("jenis_kelamin")
		if gender == "" {
			gender = query.Get("jenis_kelamin_dominan")
		}

		if query.Get("kecamatan") != "" &&
			record.Region != query.Get("kecamatan") {
			continue
		}

		if query.Get("kabupaten") != "" &&
			record.Regency != query.Get("kabupaten") {
			continue
		}

		if buyerType != "" && record.BuyerType != buyerType {
			continue
		}

		if gender != "" && record.Gender != gender {
			continue
		}

		if farmerID != "" && record.FarmerID != farmerID {
			continue
		}

		if query.Get("kategori_berat") != "" &&
			record.Category != query.Get("kategori_berat") {
			continue
		}

		result = append(result, record)
	}

	return result
}

func rounded(value float64) int64 {
	return int64(math.Round(value))
}

func roundedOrZero(value float64) int64 {
	return rounded(value)
}

func weightedPrice(records []Record) float64 {
	var weighted, totalWeight float64

	for _, record := range records {
		currentWeight := record.value("berat_rata_rata_kg") *
			record.value("jumlah_ternak")

		if currentWeight <= 0 {
			continue
		}

		price := record.value("harga_jual_per_kg")
		if price <= 0 {
			continue
		}

		weighted += price * currentWeight
		totalWeight += currentWeight
	}

	if totalWeight == 0 {
		return 0
	}
	return weighted / totalWeight
}

func summary(records []Record, query url.Values) map[string]any {
	data := filtered(records, query)

	var totalAnimals, revenue float64
	regions := make(map[string]bool)

	for _, record := range data {
		totalAnimals += record.value("jumlah_ternak")
		revenue += record.value("total_penjualan")

		if record.Region != "" {
			regions[record.Region] = true
		}
	}

	return map[string]any{
		"total_transaksi":      len(data),
		"total_ternak_terjual": int64(totalAnimals),
		"total_babi_terjual":   int64(totalAnimals),
		"rata_harga_kg":        rounded(weightedPrice(data)),
		"jumlah_kecamatan":     len(regions),
		"total_penjualan":      int64(revenue),
		"total_pendapatan":     int64(revenue)}
}

type priceAggregate struct {
	average float64
	highest float64
	lowest  float64
	weight  float64
}

func addAggregate(groups map[string]*priceAggregate, key string, record Record) {
	price := record.value("harga_jual_per_kg")
	weight := record.value("berat_rata_rata_kg") *
		record.value("jumlah_ternak")

	if price <= 0 || weight <= 0 {
		return
	}

	group := groups[key]

	if group == nil {
		group = &priceAggregate{
			highest: price,
			lowest:  price,
		}
		groups[key] = group
	}

	group.average += price * weight
	group.weight += weight

	if price > group.highest {
		group.highest = price
	}

	if price < group.lowest {
		group.lowest = price
	}
}

func priceTrends(records []Record, query url.Values) map[string]any {
	baseQuery := url.Values{}

	for _, key := range []string{
		"start",
		"end",
		"kecamatan",
		"jenis_pembeli",
		"jalur_penjualan",
	} {
		if value := query.Get(key); value != "" {
			baseQuery.Set(key, value)
		}
	}

	base := filtered(records, baseQuery)
	availableYears := make(map[int]bool)
	for _, row := range base {
		availableYears[row.Date.Year()] = true
	}
	years := make([]int, 0, len(availableYears))
	for year := range availableYears {
		years = append(years, year)
	}
	sort.Ints(years)

	weeklyData := base

	if month := query.Get("weekly_month"); month != "" {
		parsed, err := time.Parse("2006-01", month)

		if err != nil {
			weeklyData = nil
		} else {
			weeklyData = make([]Record, 0)

			for _, row := range base {
				if row.Date.Year() == parsed.Year() &&
					row.Date.Month() == parsed.Month() {
					weeklyData = append(weeklyData, row)
				}
			}
		}
	}

	weeklyGroups := make(map[string]*priceAggregate)

	for _, row := range weeklyData {
		weekday := (int(row.Date.Weekday()) + 6) % 7
		monday := row.Date.AddDate(0, 0, -weekday)

		addAggregate(
			weeklyGroups,
			monday.Format("2006-01-02"),
			row,
		)
	}

	weeklyKeys := sortedKeys(weeklyGroups)

	weeklyLabels := []string{}
	weeklyAverage := []int64{}
	weeklyHighest := []int64{}
	weeklyLowest := []int64{}

	for i, key := range weeklyKeys {
		group := weeklyGroups[key]

		weeklyLabels = append(
			weeklyLabels,
			"Minggu "+strconv.Itoa(i+1),
		)

		average := float64(0)
		if group.weight > 0 {
			average = group.average / group.weight
		}

		weeklyAverage = append(weeklyAverage, rounded(average))
		weeklyHighest = append(weeklyHighest, rounded(group.highest))
		weeklyLowest = append(weeklyLowest, rounded(group.lowest))
	}

	monthlyGroups := make(map[string]*priceAggregate)

	monthlyBase := base
	selectedMonthYear := 0
	if yearValue := query.Get("monthly_year"); yearValue != "" {
		year, err := strconv.Atoi(yearValue)
		if err != nil {
			monthlyBase = nil
		} else {
			selectedMonthYear = year
			filteredByYear := make([]Record, 0)
			for _, row := range base {
				if row.Date.Year() == year {
					filteredByYear = append(filteredByYear, row)
				}
			}
			monthlyBase = filteredByYear
		}
	}
	if selectedMonthYear == 0 {
		for _, row := range monthlyBase {
			if row.Date.Year() > selectedMonthYear {
				selectedMonthYear = row.Date.Year()
			}
		}
		filteredByYear := make([]Record, 0)
		for _, row := range monthlyBase {
			if row.Date.Year() == selectedMonthYear {
				filteredByYear = append(filteredByYear, row)
			}
		}
		monthlyBase = filteredByYear
	}

	for _, row := range monthlyBase {
		addAggregate(
			monthlyGroups,
			row.Date.Format("2006-01"),
			row,
		)
	}

	monthlyLabels := []string{}
	monthlyAverage := []any{}
	monthlyHighest := []any{}
	monthlyLowest := []any{}
	monthNames := []string{"Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"}

	for month := 1; month <= 12; month++ {
		key := strconv.Itoa(month)
		if month < 10 {
			key = "0" + key
		}
		monthKey := strconv.Itoa(selectedMonthYear) + "-" + key

		monthlyLabels = append(monthlyLabels, monthNames[month-1])
		group := monthlyGroups[monthKey]
		if group == nil {
			monthlyAverage = append(monthlyAverage, nil)
			monthlyHighest = append(monthlyHighest, nil)
			monthlyLowest = append(monthlyLowest, nil)
			continue
		}

		average := float64(0)
		if group.weight > 0 {
			average = group.average / group.weight
		}
		monthlyAverage = append(monthlyAverage, rounded(average))
		monthlyHighest = append(monthlyHighest, rounded(group.highest))
		monthlyLowest = append(monthlyLowest, rounded(group.lowest))
	}

	sort.Slice(weeklyData, func(i, j int) bool {
		return weeklyData[i].Date.Before(weeklyData[j].Date)
	})

	rows := make([]map[string]any, 0, len(weeklyData))

	for _, row := range weeklyData {
		rows = append(rows, row.json())
	}

	return map[string]any{
		"years": years,
		"weekly": map[string]any{
			"labels":  weeklyLabels,
			"average": weeklyAverage,
			"highest": weeklyHighest,
			"lowest":  weeklyLowest,
		},
		"monthly": map[string]any{
			"year":    selectedMonthYear,
			"labels":  monthlyLabels,
			"average": monthlyAverage,
			"highest": monthlyHighest,
			"lowest":  monthlyLowest,
		},
		"rows": rows,
	}
}

func sortedKeys[T any](items map[string]T) []string {
	keys := make([]string, 0, len(items))

	for key := range items {
		keys = append(keys, key)
	}

	sort.Strings(keys)

	return keys
}

func regional(records []Record, query url.Values) []map[string]any {
	groups := make(map[string][]Record)

	for _, row := range filtered(records, query) {
		groups[row.Region] = append(groups[row.Region], row)
	}

	result := make([]map[string]any, 0, len(groups))

	for _, region := range sortedKeys(groups) {
		rows := groups[region]

		label := region
		if label == "" {
			label = "Belum tersedia"
		}

		var totalAnimals, revenue float64

		for _, row := range rows {
			totalAnimals += row.value("jumlah_ternak")
			revenue += row.value("total_penjualan")
		}

		result = append(result, map[string]any{
			"kecamatan":       label,
			"transaksi":       len(rows),
			"jumlah_ternak":   int64(totalAnimals),
			"harga_rata_rata": rounded(weightedPrice(rows)),
			"total_penjualan": int64(revenue),
		})
	}

	return result
}

func populationComparison(records []Record, query url.Values) map[string]any {
	first := query.Get("wilayah1")
	second := query.Get("wilayah2")

	if first == "" || second == "" {
		return map[string]any{
			"data":  []any{},
			"error": "Pilih dua kecamatan untuk dibandingkan.",
		}
	}

	if first == second {
		return map[string]any{
			"data":  []any{},
			"error": "Pilih dua kecamatan yang berbeda.",
		}
	}

	filters := url.Values{}
	filters.Set("start", query.Get("start"))
	filters.Set("end", query.Get("end"))
	filters.Set("jenis_pembeli", query.Get("jenis_pembeli"))

	data := filtered(records, filters)
	result := make([]map[string]any, 0, 2)

	for _, region := range []string{first, second} {
		rows := make([]Record, 0)

		for _, row := range data {
			if row.Region == region {
				rows = append(rows, row)
			}
		}

		var totalAnimals, revenue float64

		for _, row := range rows {
			totalAnimals += row.value("jumlah_ternak")
			revenue += row.value("total_penjualan")
		}

		result = append(result, map[string]any{
			"kecamatan":       region,
			"transaksi":       len(rows),
			"jumlah_ternak":   int64(totalAnimals),
			"harga_rata_rata": rounded(weightedPrice(rows)),
			"total_penjualan": int64(revenue),
		})
	}

	return map[string]any{"data": result}
}

func salesChannels(records []Record, query url.Values) []map[string]any {
	groups := make(map[string][]Record)

	for _, row := range filtered(records, query) {
		label := row.BuyerType

		if label == "" {
			label = "Belum tersedia"
		}

		groups[label] = append(groups[label], row)
	}

	result := make([]map[string]any, 0, len(groups))

	for _, buyerType := range sortedKeys(groups) {
		rows := groups[buyerType]

		var totalAnimals float64

		for _, row := range rows {
			totalAnimals += row.value("jumlah_ternak")
		}

		result = append(result, map[string]any{
			"jenis_pembeli":   buyerType,
			"jalur_penjualan": buyerType,
			"transaksi":       len(rows),
			"jumlah_ternak":   int64(totalAnimals),
			"jumlah_babi":     int64(totalAnimals),
			"harga_rata_rata": rounded(weightedPrice(rows)),
		})
	}

	return result
}

func animalCategories(records []Record, query url.Values) map[string]any {
	data := filtered(records, query)

	grouped := make(map[string][]Record)
	gender := make(map[string]float64)

	for _, category := range animalCategoryLabels {
		grouped[category] = nil
	}

	for _, row := range data {
		category := row.Category

		if _, exists := grouped[category]; !exists {
			continue
		}

		grouped[category] = append(grouped[category], row)
		gender[row.Gender] += row.value("jumlah_ternak")
	}

	counts := []int64{}
	prices := []int64{}
	revenues := []int64{}

	for _, category := range animalCategoryLabels {
		rows := grouped[category]

		var count, revenue float64

		for _, row := range rows {
			count += row.value("jumlah_ternak")
			revenue += row.value("total_penjualan")
		}

		counts = append(counts, int64(count))
		prices = append(prices, rounded(weightedPrice(rows)))
		revenues = append(revenues, rounded(revenue))
	}

	genderCounts := make(map[string]int64)

	for key, value := range gender {
		genderCounts[key] = int64(value)
	}

	return map[string]any{
		"labels":     animalCategoryLabels,
		"jumlah":     counts,
		"rata_harga": prices,
		"pendapatan": revenues,
		"gender":     genderCounts,
	}
}

func quantile(values []float64, probability float64) float64 {
	if len(values) == 0 {
		return 0
	}

	sorted := append([]float64(nil), values...)
	sort.Float64s(sorted)

	position := float64(len(sorted)-1) * probability
	lower := int(math.Floor(position))
	upper := int(math.Ceil(position))

	return sorted[lower] +
		(sorted[upper]-sorted[lower])*
			(position-float64(lower))
}

func summarizeRegion(records []Record, region, category string) map[string]any {
	values := make([]float64, 0)

	for _, row := range records {
		if row.Region != region {
			continue
		}

		if category != "" && row.Category != category {
			continue
		}

		price := row.value("harga_jual_per_kg")

		if price <= 0 {
			continue
		}

		values = append(values, price)
	}

	if len(values) == 0 {
		return map[string]any{
			"average":      nil,
			"transactions": 0,
			"values":       []float64{},
			"stats":        nil,
		}
	}

	var total float64

	for _, value := range values {
		total += value
	}

	result := map[string]any{
		"average":      rounded(total / float64(len(values))),
		"transactions": len(values),
		"values":       values,
		"stats":        nil,
	}

	if len(values) >= 2 {
		q1 := quantile(values, .25)
		median := quantile(values, .5)
		q3 := quantile(values, .75)
		iqr := q3 - q1

		lowerFence := q1 - 1.5*iqr
		upperFence := q3 + 1.5*iqr

		minimum := math.Inf(1)
		maximum := math.Inf(-1)

		outliers := make([]float64, 0)

		for _, value := range values {
			if value < lowerFence || value > upperFence {
				outliers = append(outliers, value)
			} else {
				minimum = math.Min(minimum, value)
				maximum = math.Max(maximum, value)
			}
		}

		if math.IsInf(minimum, 1) {
			minimum = quantile(values, 0)
			maximum = quantile(values, 1)
		}

		result["stats"] = map[string]any{
			"minimum":  minimum,
			"q1":       q1,
			"median":   median,
			"q3":       q3,
			"maximum":  maximum,
			"outliers": outliers,
		}
	}

	return result
}

func categoryComparison(records []Record, query url.Values) map[string]any {
	regionA := query.Get("region_a")
	regionB := query.Get("region_b")

	buyerType := query.Get("jenis_pembeli")
	if buyerType == "" {
		buyerType = query.Get("sales_channel")
	}

	data := filtered(records, query)

	if buyerType != "" {
		filteredData := make([]Record, 0, len(data))

		for _, row := range data {
			if row.BuyerType == buyerType {
				filteredData = append(filteredData, row)
			}
		}

		data = filteredData
	}

	overallA := summarizeRegion(data, regionA, "")
	overallB := summarizeRegion(data, regionB, "")

	var difference, percentage any
	higher := "Data tidak tersedia"

	averageA, okA := overallA["average"].(int64)
	averageB, okB := overallB["average"].(int64)

	if okA && okB {
		diff := int64(math.Abs(float64(averageA - averageB)))
		difference = diff

		if averageB != 0 {
			percentage = math.Round(
				float64(diff)/float64(averageB)*1000,
			) / 10
		}

		if diff == 0 {
			higher = "Sama"
		} else if averageA > averageB {
			higher = regionA
		} else {
			higher = regionB
		}
	}

	comparison := make(map[string]any)
	heatmap := make([]map[string]any, 0)
	boxplot := make([]map[string]any, 0)

	for _, category := range animalCategoryLabels {
		a := summarizeRegion(data, regionA, category)
		b := summarizeRegion(data, regionB, category)

		categoryHigher := "Data tidak tersedia"

		avgA, existsA := a["average"].(int64)
		avgB, existsB := b["average"].(int64)

		if existsA && existsB {
			if avgA == avgB {
				categoryHigher = "Sama"
			} else if avgA > avgB {
				categoryHigher = regionA
			} else {
				categoryHigher = regionB
			}
		}

		comparison[category] = map[string]any{
			"A":      a,
			"B":      b,
			"higher": categoryHigher,
		}

		heatmap = append(heatmap, map[string]any{
			"category": category,
			"A":        a["average"],
			"B":        b["average"],
		})

		boxplot = append(boxplot, map[string]any{
			"category": category,
			"A":        a["stats"],
			"B":        b["stats"],
			"A_values": a["values"],
			"B_values": b["values"],
		})
	}

	regions := make(map[string]bool)
	buyerTypes := make(map[string]bool)

	for _, row := range data {
		if row.Region != "" {
			regions[row.Region] = true
		}

		if row.BuyerType != "" {
			buyerTypes[row.BuyerType] = true
		}
	}

	if regionA != "" {
		regions[regionA] = true
	}

	if regionB != "" {
		regions[regionB] = true
	}

	return map[string]any{
		"regions":       sortedKeys(regions),
		"channels":      sortedKeys(buyerTypes),
		"region_a":      regionA,
		"region_b":      regionB,
		"sales_channel": buyerType,
		"jenis_pembeli": buyerType,
		"categories":    animalCategoryLabels,
		"overall": map[string]any{
			"A":          overallA,
			"B":          overallB,
			"difference": difference,
			"percentage": percentage,
			"higher":     higher,
		},
		"category_comparison": comparison,
		"heatmap":             heatmap,
		"boxplot":             boxplot,
	}
}

func dataQuality(records []Record) map[string]any {
	missing := countMissing(records)

	seen := make(map[string]bool)
	duplicates := 0
	invalidWeight := 0
	invalidPrice := 0

	regions := make(map[string]bool)
	buyerTypes := make(map[string]bool)

	for _, row := range records {
		if row.ID != "" {
			if seen[row.ID] {
				duplicates++
			}
			seen[row.ID] = true
		}

		if row.value("berat_rata_rata_kg") <= 0 ||
			row.value("total_berat_kg") <= 0 {
			invalidWeight++
		}

		if row.value("harga_jual_per_kg") <= 0 {
			invalidPrice++
		}

		if row.Region != "" {
			regions[row.Region] = true
		}

		if row.BuyerType != "" {
			buyerTypes[row.BuyerType] = true
		}
	}

	checks := []struct {
		name  string
		count int
	}{
		{"Data kosong", missing},
		{"Duplikasi transaksi", duplicates},
		{"Berat tidak valid", invalidWeight},
		{"Harga tidak valid", invalidPrice},
	}

	checkJSON := make([]map[string]any, 0, len(checks))
	totalIssues := 0

	for _, check := range checks {
		totalIssues += check.count

		status := "Valid"
		if check.count > 0 {
			status = "Perlu pemeriksaan"
		}

		checkJSON = append(checkJSON, map[string]any{
			"nama":   check.name,
			"jumlah": check.count,
			"status": status,
		})
	}

	return map[string]any{
		"total_baris":       len(records),
		"total_masalah":     totalIssues,
		"checks":            checkJSON,
		"buyer_type_count":  len(buyerTypes),
		"channel_available": len(buyerTypes),
		"region_count":      len(regions),
	}
}

func countMissing(records []Record) int {
	total := 0

	for _, record := range records {
		total += record.Missing
	}

	return total
}
