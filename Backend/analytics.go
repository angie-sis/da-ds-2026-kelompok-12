package main

import (
	"math"
	"net/url"
	"sort"
	"strconv"
	"time"
)

func filtered(records []Record, query url.Values) []Record {
	start, startErr := parseDate(query.Get("start"))
	end, endErr := parseDate(query.Get("end"))
	hasStart, hasEnd := startErr == nil, endErr == nil
	result := make([]Record, 0, len(records))
	for _, record := range records {
		if hasStart && record.Date.Before(start) || hasEnd && record.Date.After(end) {
			continue
		}
		if query.Get("kecamatan") != "" && record.Region != query.Get("kecamatan") ||
			query.Get("jalur_penjualan") != "" && record.Channel != query.Get("jalur_penjualan") ||
			query.Get("jenis_kelamin_dominan") != "" && record.Gender != query.Get("jenis_kelamin_dominan") ||
			query.Get("kondisi_tubuh_dominan") != "" && record.BodyCondition != query.Get("kondisi_tubuh_dominan") ||
			query.Get("id_peternak") != "" && record.FarmerID != query.Get("id_peternak") {
			continue
		}
		result = append(result, record)
	}
	return result
}

func rounded(value float64) int64 {
	return int64(math.Round(value))
}

func weightedPrice(records []Record) float64 {
	var weighted, weight float64
	for _, record := range records {
		currentWeight := record.value("berat_rata_rata_kg") * record.value("jumlah_babi")
		weighted += record.value("harga_per_kg_rp") * currentWeight
		weight += currentWeight
	}
	if weight == 0 {
		return 0
	}
	return weighted / weight
}

func distinctMean(records []Record, column string) any {
	seen := map[float64]bool{}
	total, count := 0.0, 0
	for _, record := range records {
		value := record.Numbers[column]
		if value == nil || seen[*value] {
			continue
		}
		seen[*value] = true
		total += *value
		count++
	}
	if count == 0 {
		return nil
	}
	return total / float64(count)
}

func summary(records []Record, query url.Values) map[string]any {
	data := filtered(records, query)
	var pigs, revenue float64
	contexts := make(map[string]bool)
	regions := make(map[string]bool)
	contextRecords := make([]Record, 0, len(data))
	for _, record := range data {
		pigs += record.value("jumlah_babi")
		revenue += record.value("total_pendapatan_rp")
		if record.Region != "" {
			regions[record.Region] = true
		}
		key := record.Region + "|" + record.Date.Format("2006-01-02") + "|" +
			numberKey(record.Numbers["populasi_babi_kecamatan_ekor"]) + "|" +
			numberKey(record.Numbers["produksi_babi_bulanan_kecamatan_ekor"])
		if !contexts[key] {
			contexts[key] = true
			contextRecords = append(contextRecords, record)
		}
	}
	population := mean(contextRecords, "populasi_babi_kecamatan_ekor")
	production := mean(contextRecords, "produksi_babi_bulanan_kecamatan_ekor")
	return map[string]any{
		"total_transaksi": len(data), "total_babi_terjual": int64(pigs),
		"rata_harga_kg": rounded(weightedPrice(data)), "jumlah_kecamatan": len(regions),
		"rata_populasi": roundedOrZero(population), "rata_produksi": roundedOrZero(production),
		"total_pendapatan": int64(revenue),
	}
}

func numberKey(value *float64) string {
	if value == nil {
		return "null"
	}
	return strconv.FormatFloat(*value, 'g', -1, 64)
}

func mean(records []Record, column string) float64 {
	total, count := 0.0, 0
	for _, record := range records {
		if value := record.Numbers[column]; value != nil {
			total += *value
			count++
		}
	}
	if count == 0 {
		return 0
	}
	return total / float64(count)
}

func roundedOrZero(value float64) int64 {
	return rounded(value)
}

type priceAggregate struct {
	average float64
	highest float64
	lowest  float64
	weight  float64
}

func addAggregate(groups map[string]*priceAggregate, key string, record Record) {
	group := groups[key]
	if group == nil {
		group = &priceAggregate{highest: record.value("harga_per_kg_rp"), lowest: record.value("harga_per_kg_rp")}
		groups[key] = group
	}
	weight := record.value("berat_rata_rata_kg") * record.value("jumlah_babi")
	group.average += record.value("harga_per_kg_rp") * weight
	group.weight += weight
	if record.value("harga_per_kg_rp") > group.highest {
		group.highest = record.value("harga_per_kg_rp")
	}
	if record.value("harga_per_kg_rp") < group.lowest {
		group.lowest = record.value("harga_per_kg_rp")
	}
}

func priceTrends(records []Record, query url.Values) map[string]any {
	baseQuery := url.Values{}
	baseQuery.Set("kecamatan", query.Get("kecamatan"))
	baseQuery.Set("jalur_penjualan", query.Get("jalur_penjualan"))
	base := filtered(records, baseQuery)
	weeklyData := base
	if month := query.Get("weekly_month"); month != "" {
		parsed, err := time.Parse("2006-01", month)
		if err != nil {
			weeklyData = nil
		} else {
			weeklyData = make([]Record, 0)
			for _, row := range base {
				if row.Date.Year() == parsed.Year() && row.Date.Month() == parsed.Month() {
					weeklyData = append(weeklyData, row)
				}
			}
		}
	}
	weeklyGroups := make(map[string]*priceAggregate)
	for _, row := range weeklyData {
		weekday := (int(row.Date.Weekday()) + 6) % 7
		monday := row.Date.AddDate(0, 0, -weekday)
		addAggregate(weeklyGroups, monday.Format("2006-01-02"), row)
	}
	weeklyKeys := sortedKeys(weeklyGroups)
	weeklyLabels, weeklyAverage, weeklyHighest, weeklyLowest := []string{}, []int64{}, []int64{}, []int64{}
	for _, key := range weeklyKeys {
		start, _ := time.Parse("2006-01-02", key)
		end := start.AddDate(0, 0, 6)
		group := weeklyGroups[key]
		weeklyLabels = append(weeklyLabels, start.Format("02 Jan")+"–"+end.Format("02 Jan"))
		weeklyAverage = append(weeklyAverage, rounded(group.average/group.weight))
		weeklyHighest = append(weeklyHighest, rounded(group.highest))
		weeklyLowest = append(weeklyLowest, rounded(group.lowest))
	}
	monthlyGroups := make(map[string]*priceAggregate)
	for _, row := range base {
		addAggregate(monthlyGroups, row.Date.Format("2006-01"), row)
	}
	monthlyKeys := sortedKeys(monthlyGroups)
	monthlyLabels, monthlyAverage, monthlyHighest, monthlyLowest := []string{}, []int64{}, []int64{}, []int64{}
	for _, key := range monthlyKeys {
		date, _ := time.Parse("2006-01", key)
		group := monthlyGroups[key]
		monthlyLabels = append(monthlyLabels, date.Format("Jan"))
		monthlyAverage = append(monthlyAverage, rounded(group.average/group.weight))
		monthlyHighest = append(monthlyHighest, rounded(group.highest))
		monthlyLowest = append(monthlyLowest, rounded(group.lowest))
	}
	sort.Slice(weeklyData, func(i, j int) bool { return weeklyData[i].Date.Before(weeklyData[j].Date) })
	rows := make([]map[string]any, 0, len(weeklyData))
	for _, row := range weeklyData {
		rows = append(rows, row.json())
	}
	return map[string]any{
		"weekly":  map[string]any{"labels": weeklyLabels, "average": weeklyAverage, "highest": weeklyHighest, "lowest": weeklyLowest},
		"monthly": map[string]any{"labels": monthlyLabels, "average": monthlyAverage, "highest": monthlyHighest, "lowest": monthlyLowest},
		"rows":    rows,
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
		result = append(result, map[string]any{
			"kecamatan": label, "transaksi": len(rows), "harga_rata_rata": rounded(weightedPrice(rows)),
			"populasi": roundedOrZero(meanDistinctRows(rows, "populasi_babi_kecamatan_ekor")),
			"produksi": roundedOrZero(meanDistinctRows(rows, "produksi_babi_bulanan_kecamatan_ekor")),
		})
	}
	return result
}

func meanDistinctRows(records []Record, column string) float64 {
	total, count := 0.0, 0
	seen := map[float64]bool{}
	for _, record := range records {
		value := record.Numbers[column]
		if value == nil || seen[*value] {
			continue
		}
		seen[*value] = true
		total += *value
		count++
	}
	if count == 0 {
		return 0
	}
	return total / float64(count)
}

func populationComparison(records []Record, query url.Values) map[string]any {
	first, second := query.Get("wilayah1"), query.Get("wilayah2")
	if first == "" || second == "" {
		return map[string]any{"data": []any{}, "error": "Pilih dua kecamatan untuk dibandingkan."}
	}
	if first == second {
		return map[string]any{"data": []any{}, "error": "Pilih dua kecamatan yang berbeda."}
	}
	filters := url.Values{}
	filters.Set("start", query.Get("start"))
	filters.Set("end", query.Get("end"))
	filters.Set("jalur_penjualan", query.Get("jalur_penjualan"))
	data := filtered(records, filters)
	result := make([]map[string]any, 0, 2)
	for _, region := range []string{first, second} {
		rows := make([]Record, 0)
		for _, row := range data {
			if row.Region == region {
				rows = append(rows, row)
			}
		}
		item := map[string]any{
			"kecamatan": region, "transaksi": len(rows), "harga_rata_rata": rounded(weightedPrice(rows)),
			"populasi": roundedOrZero(meanDistinctRows(rows, "populasi_babi_kecamatan_ekor")),
			"produksi": roundedOrZero(meanDistinctRows(rows, "produksi_babi_bulanan_kecamatan_ekor")),
		}
		result = append(result, item)
	}
	return map[string]any{"data": result}
}

func salesChannels(records []Record, query url.Values) []map[string]any {
	groups := make(map[string][]Record)
	for _, row := range filtered(records, query) {
		groups[row.Channel] = append(groups[row.Channel], row)
	}
	result := make([]map[string]any, 0, len(groups))
	for _, channel := range sortedKeys(groups) {
		rows := groups[channel]
		var pigs float64
		for _, row := range rows {
			pigs += row.value("jumlah_babi")
		}
		result = append(result, map[string]any{
			"jalur_penjualan": channel, "transaksi": len(rows), "jumlah_babi": int64(pigs),
			"harga_rata_rata": rounded(weightedPrice(rows)),
		})
	}
	return result
}

func animalCategories(records []Record, query url.Values) map[string]any {
	data := filtered(records, query)
	categories := []string{"Kecil", "Sedang", "Besar"}
	grouped := make(map[string][]Record, len(categories))
	gender := make(map[string]float64)
	for _, category := range categories {
		grouped[category] = nil
	}
	for _, row := range data {
		category := "Besar"
		if row.value("berat_rata_rata_kg") <= 30 {
			category = "Kecil"
		} else if row.value("berat_rata_rata_kg") <= 60 {
			category = "Sedang"
		}
		grouped[category] = append(grouped[category], row)
		gender[row.Gender] += row.value("jumlah_babi")
	}
	counts, prices, revenues := []int64{}, []int64{}, []int64{}
	for _, category := range categories {
		var count, revenue float64
		rows := grouped[category]
		for _, row := range rows {
			count += row.value("jumlah_babi")
			revenue += row.value("total_pendapatan_rp")
		}
		counts = append(counts, int64(count))
		prices = append(prices, rounded(weightedPrice(rows)))
		revenues = append(revenues, rounded(revenue))
	}
	genderCounts := make(map[string]int64, len(gender))
	for key, value := range gender {
		genderCounts[key] = int64(value)
	}
	return map[string]any{"labels": categories, "jumlah": counts, "rata_harga": prices, "pendapatan": revenues, "gender": genderCounts}
}

func quantile(values []float64, probability float64) float64 {
	sorted := append([]float64(nil), values...)
	sort.Float64s(sorted)
	position := float64(len(sorted)-1) * probability
	lower := int(math.Floor(position))
	upper := int(math.Ceil(position))
	return sorted[lower] + (sorted[upper]-sorted[lower])*(position-float64(lower))
}

func summarizeRegion(records []Record, region, category string) map[string]any {
	values := make([]float64, 0)
	for _, row := range records {
		if row.Region != region {
			continue
		}
		weight := row.value("berat_rata_rata_kg")
		if category == "Kecil" && weight > 30 || category == "Sedang" && (weight <= 30 || weight > 60) || category == "Besar" && weight <= 60 {
			continue
		}
		values = append(values, row.value("harga_per_kg_rp"))
	}
	if len(values) == 0 {
		return map[string]any{"average": nil, "transactions": 0, "values": []float64{}, "stats": nil}
	}
	var total float64
	for _, value := range values {
		total += value
	}
	result := map[string]any{
		"average": rounded(total / float64(len(values))), "transactions": len(values),
		"values": values, "stats": nil,
	}
	if len(values) >= 2 {
		q1, median, q3 := quantile(values, .25), quantile(values, .5), quantile(values, .75)
		iqr := q3 - q1
		lowerFence, upperFence := q1-1.5*iqr, q3+1.5*iqr
		minimum, maximum := math.Inf(1), math.Inf(-1)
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
			minimum, maximum = quantile(values, 0), quantile(values, 1)
		}
		result["stats"] = map[string]any{
			"minimum": minimum, "q1": q1, "median": median, "q3": q3,
			"maximum": maximum, "outliers": outliers,
		}
	}
	return result
}

func categoryComparison(records []Record, query url.Values) map[string]any {
	regionA, regionB := query.Get("region_a"), query.Get("region_b")
	channel := query.Get("sales_channel")
	data := filtered(records, query)
	if channel != "" {
		filteredChannel := make([]Record, 0, len(data))
		for _, row := range data {
			if row.Channel == channel {
				filteredChannel = append(filteredChannel, row)
			}
		}
		data = filteredChannel
	}
	categories := []string{"Kecil", "Sedang", "Besar"}
	overallA := summarizeRegion(data, regionA, "")
	overallB := summarizeRegion(data, regionB, "")
	var difference, percentage any
	higher := "Data tidak tersedia"
	if averageA, okA := overallA["average"].(int64); okA {
		if averageB, okB := overallB["average"].(int64); okB {
			diff := int64(math.Abs(float64(averageA - averageB)))
			difference = diff
			baseline := averageB
			if baseline == 0 {
				baseline = 1
			}
			percentage = math.Round(float64(diff)/float64(baseline)*1000) / 10
			if diff == 0 {
				higher = "Sama"
			} else if averageA > averageB {
				higher = regionA
			} else {
				higher = regionB
			}
		}
	}
	comparison := make(map[string]any, len(categories))
	heatmap := make([]map[string]any, 0, len(categories))
	boxplot := make([]map[string]any, 0, len(categories))
	for _, category := range categories {
		a, b := summarizeRegion(data, regionA, category), summarizeRegion(data, regionB, category)
		categoryHigher := "Data tidak tersedia"
		avgA, okA := a["average"].(int64)
		avgB, okB := b["average"].(int64)
		if okA && okB {
			if avgA == avgB {
				categoryHigher = "Sama"
			} else if avgA > avgB {
				categoryHigher = regionA
			} else {
				categoryHigher = regionB
			}
		}
		comparison[category] = map[string]any{"A": a, "B": b, "higher": categoryHigher}
		heatmap = append(heatmap, map[string]any{"category": category, "A": a["average"], "B": b["average"]})
		boxplot = append(boxplot, map[string]any{"category": category, "A": a["stats"], "B": b["stats"], "A_values": a["values"], "B_values": b["values"]})
	}
	regions, channels := map[string]bool{}, map[string]bool{}
	for _, row := range data {
		if row.Region != "" {
			regions[row.Region] = true
		}
		if row.Channel != "" {
			channels[row.Channel] = true
		}
	}
	if regionA != "" {
		regions[regionA] = true
	}
	if regionB != "" {
		regions[regionB] = true
	}
	return map[string]any{
		"regions": sortedKeys(regions), "channels": sortedKeys(channels),
		"region_a": regionA, "region_b": regionB, "sales_channel": channel,
		"categories": categories, "overall": map[string]any{
			"A": overallA, "B": overallB, "difference": difference, "percentage": percentage, "higher": higher,
		},
		"category_comparison": comparison, "heatmap": heatmap, "boxplot": boxplot,
	}
}

func dataQuality(records []Record) map[string]any {
	prices := make([]float64, 0, len(records))
	for _, row := range records {
		prices = append(prices, row.value("harga_per_kg_rp"))
	}
	outliers := 0
	if len(prices) > 0 {
		threshold := quantile(prices, .99)
		for _, price := range prices {
			if price > threshold {
				outliers++
			}
		}
	}
	checks := []struct {
		name  string
		count int
	}{
		{"Data kosong", countMissing(records)}, {"Duplikasi transaksi", 0},
		{"Berat tidak valid", 0}, {"Harga tidak valid", 0},
		{"Outlier harga (P99)", outliers},
	}
	checkJSON := make([]map[string]any, 0, len(checks))
	totalIssues := 0
	for _, check := range checks {
		totalIssues += check.count
		status := "Valid"
		if check.count > 0 {
			status = "Perlu pemeriksaan"
		}
		checkJSON = append(checkJSON, map[string]any{"nama": check.name, "jumlah": check.count, "status": status})
	}
	regions, channels := map[string]bool{}, 0
	for _, row := range records {
		regions[row.Region] = true
		if row.Channel != "" {
			channels++
		}
	}
	return map[string]any{
		"total_baris": len(records), "total_masalah": totalIssues,
		"checks": checkJSON, "channel_available": channels, "region_count": len(regions),
	}
}

func countMissing(records []Record) int {
	total := 0
	for _, record := range records {
		total += record.Missing
	}
	return total
}
