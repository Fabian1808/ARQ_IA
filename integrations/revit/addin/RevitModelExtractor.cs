using System;
using System.Collections.Generic;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;

namespace ArqAi.RevitAddin
{
    /// <summary>
    /// Extractor de solo lectura sobre el documento activo de Revit.
    /// Debe ejecutarse en el hilo principal mediante IExternalCommand o ExternalEvent.
    /// </summary>
    public static class RevitModelExtractor
    {
        public static ExtractionReport Extract(Document doc, string revitVersion)
        {
            if (doc == null)
            {
                throw new ArgumentNullException(nameof(doc));
            }

            var report = new ExtractionReport
            {
                SourceDocument = doc.Title ?? "SinTitulo",
                DocumentPath = doc.PathName ?? string.Empty,
                RevitVersion = revitVersion ?? string.Empty,
                ExtractedAtUtc = DateTime.UtcNow.ToString("O")
            };

            ExtractRooms(doc, report);
            ExtractOpenings(doc, BuiltInCategory.OST_Doors, "Puerta", report);
            ExtractOpenings(doc, BuiltInCategory.OST_Windows, "Ventana", report);

            if (report.Rooms.Count == 0)
            {
                report.Warnings.Add("No se encontraron habitaciones (Rooms) en el modelo.");
            }

            return report;
        }

        private static string FormatElementId(ElementId id)
        {
            if (id == null)
            {
                return string.Empty;
            }
#if NET8_0_OR_GREATER
            return id.Value.ToString();
#else
            return id.IntegerValue.ToString();
#endif
        }

        private static string ReadStringParam(Element element, BuiltInParameter paramId)
        {
            var param = element.get_Parameter(paramId);
            if (param == null || !param.HasValue)
            {
                return string.Empty;
            }
            var raw = param.AsString();
            if (!string.IsNullOrWhiteSpace(raw))
            {
                return raw.Trim();
            }
            var formatted = param.AsValueString();
            return string.IsNullOrWhiteSpace(formatted) ? string.Empty : formatted.Trim();
        }

        private static double? ReadLengthMeters(Element instance, ElementType symbol, BuiltInParameter paramId)
        {
            var param = instance.get_Parameter(paramId);
            if ((param == null || !param.HasValue) && symbol != null)
            {
                param = symbol.get_Parameter(paramId);
            }
            if (param == null || !param.HasValue || param.StorageType != StorageType.Double)
            {
                return null;
            }
            return Math.Round(UnitUtils.ConvertFromInternalUnits(param.AsDouble(), UnitTypeId.Meters), 4);
        }

        private static string ReadLevelName(Document doc, Element element)
        {
            if (element.LevelId != null && element.LevelId != ElementId.InvalidElementId)
            {
                var level = doc.GetElement(element.LevelId) as Level;
                if (level != null)
                {
                    return level.Name ?? string.Empty;
                }
            }
            return string.Empty;
        }

        private static void CheckEmpty(List<string> target, string label, string value)
        {
            if (string.IsNullOrWhiteSpace(value))
            {
                target.Add(label);
            }
        }

        private static void ExtractRooms(Document doc, ExtractionReport report)
        {
            var collector = new FilteredElementCollector(doc)
                .OfCategory(BuiltInCategory.OST_Rooms)
                .WhereElementIsNotElementType();

            foreach (var elem in collector)
            {
                if (!(elem is Room room))
                {
                    continue;
                }

                string status;
                double? areaM2 = null;
                double? perimeterM = null;

                if (room.Location == null)
                {
                    status = "NotPlaced";
                }
                else if (room.Area <= 0.0)
                {
                    status = "Unenclosed";
                }
                else
                {
                    status = "Placed";
                    areaM2 = Math.Round(UnitUtils.ConvertFromInternalUnits(room.Area, UnitTypeId.SquareMeters), 4);
                    perimeterM = Math.Round(UnitUtils.ConvertFromInternalUnits(room.Perimeter, UnitTypeId.Meters), 4);
                }

                var name = ReadStringParam(room, BuiltInParameter.ROOM_NAME);
                var number = ReadStringParam(room, BuiltInParameter.ROOM_NUMBER);
                var levelName = ReadLevelName(doc, room);

                var record = new RoomRecord
                {
                    ElementId = FormatElementId(room.Id),
                    UniqueId = room.UniqueId ?? string.Empty,
                    Number = number,
                    Name = name,
                    Level = levelName,
                    Status = status,
                    AreaM2 = areaM2,
                    PerimeterM = perimeterM
                };

                CheckEmpty(record.EmptyParameters, "Name", name);
                CheckEmpty(record.EmptyParameters, "Number", number);
                CheckEmpty(record.EmptyParameters, "Level", levelName);
                if (status != "Placed")
                {
                    report.Warnings.Add(
                        $"Habitacion {record.Number} ({record.ElementId}) con estado {status}."
                    );
                }

                report.Rooms.Add(record);
            }
        }

        private static void ExtractOpenings(
            Document doc,
            BuiltInCategory category,
            string categoryLabel,
            ExtractionReport report
        )
        {
            var collector = new FilteredElementCollector(doc)
                .OfCategory(category)
                .WhereElementIsNotElementType();

            foreach (var elem in collector)
            {
                var symbol = doc.GetElement(elem.GetTypeId()) as ElementType;
                var familyName = symbol?.FamilyName ?? string.Empty;
                var typeName = symbol?.Name ?? string.Empty;
                var levelName = ReadLevelName(doc, elem);
                var mark = ReadStringParam(elem, BuiltInParameter.ALL_MODEL_MARK);
                var comments = ReadStringParam(elem, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS);

                var widthParam = category == BuiltInCategory.OST_Windows
                    ? BuiltInParameter.WINDOW_WIDTH
                    : BuiltInParameter.DOOR_WIDTH;
                var heightParam = category == BuiltInCategory.OST_Windows
                    ? BuiltInParameter.WINDOW_HEIGHT
                    : BuiltInParameter.DOOR_HEIGHT;

                var record = new OpeningRecord
                {
                    ElementId = FormatElementId(elem.Id),
                    UniqueId = elem.UniqueId ?? string.Empty,
                    Category = categoryLabel,
                    Family = familyName,
                    TypeName = typeName,
                    Level = levelName,
                    Mark = mark,
                    Comments = comments,
                    WidthM = ReadLengthMeters(elem, symbol, widthParam),
                    HeightM = ReadLengthMeters(elem, symbol, heightParam)
                };

                CheckEmpty(record.EmptyParameters, "Mark", mark);
                CheckEmpty(record.EmptyParameters, "Comments", comments);
                CheckEmpty(record.EmptyParameters, "Level", levelName);
                if (!record.WidthM.HasValue)
                {
                    record.EmptyParameters.Add("Width");
                }
                if (!record.HeightM.HasValue)
                {
                    record.EmptyParameters.Add("Height");
                }

                report.Openings.Add(record);
            }
        }
    }
}
