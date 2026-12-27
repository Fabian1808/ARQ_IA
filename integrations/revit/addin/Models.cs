using System;
using System.Collections.Generic;

namespace ArqAi.RevitAddin
{
    public sealed class ExtractionReport
    {
        public string SourceDocument { get; set; } = string.Empty;
        public string DocumentPath { get; set; } = string.Empty;
        public string RevitVersion { get; set; } = string.Empty;
        public string ExtractedAtUtc { get; set; } = DateTime.UtcNow.ToString("O");
        public string Method { get; set; } = "Revit API FilteredElementCollector (ReadOnly)";
        public string LengthUnits { get; set; } = "m";
        public string AreaUnits { get; set; } = "m2";
        public string InternalSourceUnits { get; set; } = "Revit internal feet (ft / ft2)";
        public string Disclaimer { get; set; } =
            "Observaciones geometricas/BIM de solo lectura. No certifica normativa ni sustituye revision profesional.";

        public List<RoomRecord> Rooms { get; } = new List<RoomRecord>();
        public List<OpeningRecord> Openings { get; } = new List<OpeningRecord>();
        public List<string> Warnings { get; } = new List<string>();
    }

    public sealed class RoomRecord
    {
        public string ElementId { get; set; } = string.Empty;
        public string UniqueId { get; set; } = string.Empty;
        public string Number { get; set; } = string.Empty;
        public string Name { get; set; } = string.Empty;
        public string Level { get; set; } = string.Empty;
        public string Status { get; set; } = string.Empty;
        public double? AreaM2 { get; set; }
        public double? PerimeterM { get; set; }
        public List<string> EmptyParameters { get; } = new List<string>();
    }

    public sealed class OpeningRecord
    {
        public string ElementId { get; set; } = string.Empty;
        public string UniqueId { get; set; } = string.Empty;
        public string Category { get; set; } = string.Empty;
        public string Family { get; set; } = string.Empty;
        public string TypeName { get; set; } = string.Empty;
        public string Level { get; set; } = string.Empty;
        public string Mark { get; set; } = string.Empty;
        public string Comments { get; set; } = string.Empty;
        public double? WidthM { get; set; }
        public double? HeightM { get; set; }
        public List<string> EmptyParameters { get; } = new List<string>();
    }
}
