using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

namespace ArqAi.RevitAddin
{
    /// <summary>
    /// Exportadores JSON y CSV sin dependencias externas (compatible con net48 y net8.0).
    /// </summary>
    public static class Exporters
    {
        public static void WriteJson(ExtractionReport report, string path)
        {
            var sb = new StringBuilder();
            sb.AppendLine("{");
            AppendField(sb, "source_document", report.SourceDocument, 2, true);
            AppendField(sb, "document_path", report.DocumentPath, 2, true);
            AppendField(sb, "revit_version", report.RevitVersion, 2, true);
            AppendField(sb, "extracted_at_utc", report.ExtractedAtUtc, 2, true);
            AppendField(sb, "method", report.Method, 2, true);
            AppendField(sb, "length_units", report.LengthUnits, 2, true);
            AppendField(sb, "area_units", report.AreaUnits, 2, true);
            AppendField(sb, "internal_source_units", report.InternalSourceUnits, 2, true);
            AppendField(sb, "disclaimer", report.Disclaimer, 2, true);

            sb.AppendLine("  \"rooms\": [");
            for (var i = 0; i < report.Rooms.Count; i++)
            {
                var r = report.Rooms[i];
                var comma = i < report.Rooms.Count - 1 ? "," : string.Empty;
                sb.AppendLine("    {");
                AppendField(sb, "element_id", r.ElementId, 6, true);
                AppendField(sb, "unique_id", r.UniqueId, 6, true);
                AppendField(sb, "number", r.Number, 6, true);
                AppendField(sb, "name", r.Name, 6, true);
                AppendField(sb, "level", r.Level, 6, true);
                AppendField(sb, "status", r.Status, 6, true);
                AppendNumber(sb, "area_m2", r.AreaM2, 6, true);
                AppendNumber(sb, "perimeter_m", r.PerimeterM, 6, true);
                AppendStringArray(sb, "empty_parameters", r.EmptyParameters, 6, false);
                sb.AppendLine($"    }}{comma}");
            }
            sb.AppendLine("  ],");

            sb.AppendLine("  \"openings\": [");
            for (var i = 0; i < report.Openings.Count; i++)
            {
                var o = report.Openings[i];
                var comma = i < report.Openings.Count - 1 ? "," : string.Empty;
                sb.AppendLine("    {");
                AppendField(sb, "element_id", o.ElementId, 6, true);
                AppendField(sb, "unique_id", o.UniqueId, 6, true);
                AppendField(sb, "category", o.Category, 6, true);
                AppendField(sb, "family", o.Family, 6, true);
                AppendField(sb, "type_name", o.TypeName, 6, true);
                AppendField(sb, "level", o.Level, 6, true);
                AppendField(sb, "mark", o.Mark, 6, true);
                AppendField(sb, "comments", o.Comments, 6, true);
                AppendNumber(sb, "width_m", o.WidthM, 6, true);
                AppendNumber(sb, "height_m", o.HeightM, 6, true);
                AppendStringArray(sb, "empty_parameters", o.EmptyParameters, 6, false);
                sb.AppendLine($"    }}{comma}");
            }
            sb.AppendLine("  ],");

            AppendStringArray(sb, "warnings", report.Warnings, 2, false);
            sb.AppendLine("}");

            File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
        }

        public static void WriteRoomsCsv(ExtractionReport report, string path)
        {
            var sb = new StringBuilder();
            sb.AppendLine("element_id,unique_id,number,name,level,status,area_m2,perimeter_m,empty_parameters");
            foreach (var r in report.Rooms)
            {
                sb.Append(Csv(r.ElementId)).Append(',')
                  .Append(Csv(r.UniqueId)).Append(',')
                  .Append(Csv(r.Number)).Append(',')
                  .Append(Csv(r.Name)).Append(',')
                  .Append(Csv(r.Level)).Append(',')
                  .Append(Csv(r.Status)).Append(',')
                  .Append(Num(r.AreaM2)).Append(',')
                  .Append(Num(r.PerimeterM)).Append(',')
                  .Append(Csv(string.Join(";", r.EmptyParameters)))
                  .AppendLine();
            }
            File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
        }

        public static void WriteOpeningsCsv(ExtractionReport report, string path)
        {
            var sb = new StringBuilder();
            sb.AppendLine("element_id,unique_id,category,family,type_name,level,mark,comments,width_m,height_m,empty_parameters");
            foreach (var o in report.Openings)
            {
                sb.Append(Csv(o.ElementId)).Append(',')
                  .Append(Csv(o.UniqueId)).Append(',')
                  .Append(Csv(o.Category)).Append(',')
                  .Append(Csv(o.Family)).Append(',')
                  .Append(Csv(o.TypeName)).Append(',')
                  .Append(Csv(o.Level)).Append(',')
                  .Append(Csv(o.Mark)).Append(',')
                  .Append(Csv(o.Comments)).Append(',')
                  .Append(Num(o.WidthM)).Append(',')
                  .Append(Num(o.HeightM)).Append(',')
                  .Append(Csv(string.Join(";", o.EmptyParameters)))
                  .AppendLine();
            }
            File.WriteAllText(path, sb.ToString(), new UTF8Encoding(false));
        }

        private static string JsonString(string value)
        {
            if (value == null)
            {
                return "\"\"";
            }
            var sb = new StringBuilder("\"");
            foreach (var ch in value)
            {
                switch (ch)
                {
                    case '\\': sb.Append("\\\\"); break;
                    case '"': sb.Append("\\\""); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (ch < 32)
                        {
                            sb.Append("\\u").Append(((int)ch).ToString("x4", CultureInfo.InvariantCulture));
                        }
                        else
                        {
                            sb.Append(ch);
                        }
                        break;
                }
            }
            sb.Append('"');
            return sb.ToString();
        }

        private static string Num(double? value)
        {
            return value.HasValue
                ? value.Value.ToString("0.####", CultureInfo.InvariantCulture)
                : string.Empty;
        }

        private static string Csv(string value)
        {
            var safe = (value ?? string.Empty).Replace("\"", "\"\"");
            return $"\"{safe}\"";
        }

        private static void AppendField(StringBuilder sb, string key, string value, int indent, bool comma)
        {
            sb.Append(' ', indent)
              .Append(JsonString(key))
              .Append(": ")
              .Append(JsonString(value))
              .AppendLine(comma ? "," : string.Empty);
        }

        private static void AppendNumber(StringBuilder sb, string key, double? value, int indent, bool comma)
        {
            var literal = value.HasValue
                ? value.Value.ToString("0.####", CultureInfo.InvariantCulture)
                : "null";
            sb.Append(' ', indent)
              .Append(JsonString(key))
              .Append(": ")
              .Append(literal)
              .AppendLine(comma ? "," : string.Empty);
        }

        private static void AppendStringArray(StringBuilder sb, string key, List<string> values, int indent, bool comma)
        {
            sb.Append(' ', indent).Append(JsonString(key)).Append(": [");
            for (var i = 0; i < values.Count; i++)
            {
                if (i > 0)
                {
                    sb.Append(", ");
                }
                sb.Append(JsonString(values[i]));
            }
            sb.Append(']').AppendLine(comma ? "," : string.Empty);
        }
    }
}
