;;; =========================================================================
;;; ARQ-AI - Rutinas AutoLISP de apoyo (solo lectura / no destructivas)
;;; Archivo: integrations/autocad/autolisp/arqai_tools.lsp
;;;
;;; Reglas de diseno:
;;;   - Nunca modifica ni guarda el archivo DWG original.
;;;   - Lee las unidades de $INSUNITS; jamas asume metros.
;;;   - Un contorno cerrado no equivale a un ambiente ni a area util.
;;;   - Toda salida indica fuente, unidades, metodo y advertencias.
;;;
;;; Comandos disponibles:
;;;   ARQ-INFO    Resumen del dibujo
;;;   ARQ-LAYERS  Inventario y revision de capas
;;;   ARQ-AREAS   Cuadro de areas de polilineas cerradas
;;;   ARQ-ROOMS   Identificacion asistida de textos dentro de contornos
;;;   ARQ-OPEN    Deteccion de polilineas abiertas
;;;   ARQ-DUP     Deteccion de posibles duplicados (LINE / LWPOLYLINE)
;;;   ARQ-EXPORT  Exportacion de inventario y contornos a JSON o CSV
;;;   ARQ-REPORT  Reporte TXT de observaciones
;;;
;;; Compatibilidad: AutoCAD 2018+ en Windows (y AutoCAD LT 2024+ con LISP).
;;; Uso: ejecutar APPLOAD en AutoCAD y seleccionar este archivo.
;;; =========================================================================

(vl-load-com)

;; -------------------------------------------------------------------------
;; Utilidades comunes (sin efectos sobre el dibujo)
;; -------------------------------------------------------------------------

(setq *ARQAI-TOL* 0.0001)

(defun arqai:insunits-info ( / code)
  (setq code (getvar "INSUNITS"))
  (cond
    ((= code 1) (list code "in" "pulgadas" T))
    ((= code 2) (list code "ft" "pies" T))
    ((= code 3) (list code "mi" "millas" T))
    ((= code 4) (list code "mm" "milimetros" T))
    ((= code 5) (list code "cm" "centimetros" T))
    ((= code 6) (list code "m" "metros" T))
    ((= code 7) (list code "km" "kilometros" T))
    ((= code 8) (list code "uin" "micropulgadas" T))
    ((= code 9) (list code "mil" "milipulgadas" T))
    ((= code 10) (list code "yd" "yardas" T))
    ((= code 14) (list code "dm" "decimetros" T))
    ((= code 15) (list code "dam" "decametros" T))
    ((= code 16) (list code "hm" "hectometros" T))
    (T (list code "unitless" "sin unidades declaradas" nil))
  )
)

(defun arqai:safe-json-str (s / out i ch code)
  (if (not s) (setq s ""))
  (setq out "" i 1)
  (while (<= i (strlen s))
    (setq ch (substr s i 1))
    (setq code (ascii ch))
    (cond
      ((= ch "\\") (setq out (strcat out "\\\\")))
      ((= ch "\"") (setq out (strcat out "\\\"")))
      ((= code 10) (setq out (strcat out "\\n")))
      ((= code 13) (setq out (strcat out "\\r")))
      ((= code 9)  (setq out (strcat out "\\t")))
      ((< code 32) (setq out (strcat out " ")))
      (T (setq out (strcat out ch)))
    )
    (setq i (1+ i))
  )
  out
)

(defun arqai:csv-escape (s / out i ch)
  (if (not s) (setq s ""))
  (setq out "" i 1)
  (while (<= i (strlen s))
    (setq ch (substr s i 1))
    (if (= ch "\"")
      (setq out (strcat out "\"\""))
      (setq out (strcat out ch))
    )
    (setq i (1+ i))
  )
  (strcat "\"" out "\"")
)

(defun arqai:num-str (val prec)
  (if (numberp val)
    (rtos val 2 prec)
    "0"
  )
)

(defun arqai:round-key (val tol)
  (rtos (* (fix (+ (/ val tol) (if (>= val 0.0) 0.5 -0.5))) tol) 2 4)
)

(defun arqai:assoc-inc (key alist / pair)
  (setq pair (assoc key alist))
  (if pair
    (subst (cons key (1+ (cdr pair))) pair alist)
    (cons (cons key 1) alist)
  )
)

(defun arqai:drawing-name ( / name)
  (setq name (getvar "DWGNAME"))
  (if (or (not name) (= name "")) "SinTitulo.dwg" name)
)

(defun arqai:default-export-path (ext / prefix name dotpos base)
  (setq prefix (getvar "DWGPREFIX"))
  (setq name (arqai:drawing-name))
  (setq dotpos (vl-string-position (ascii ".") name 0 T))
  (setq base (if dotpos (substr name 1 dotpos) name))
  (if (and prefix (> (strlen prefix) 0))
    (strcat prefix base "_arqai." ext)
    (strcat base "_arqai." ext)
  )
)

(defun arqai:write-lines (path lines / fh line)
  (setq fh (open path "w"))
  (if fh
    (progn
      (foreach line lines
        (write-line line fh)
      )
      (close fh)
      T
    )
    nil
  )
)

;; -------------------------------------------------------------------------
;; Inspeccion geometrica y de entidades (solo lectura)
;; -------------------------------------------------------------------------

(defun arqai:lwpoly-points (edata / pts item)
  (setq pts '())
  (foreach item edata
    (if (= (car item) 10)
      (setq pts (cons (list (cadr item) (caddr item)) pts))
    )
  )
  (reverse pts)
)

(defun arqai:lwpoly-closed-p (edata / flag)
  (setq flag (cdr (assoc 70 edata)))
  (and (numberp flag) (= (logand 1 flag) 1))
)

(defun arqai:lwpoly-has-bulge-p (edata / found item)
  (setq found nil)
  (foreach item edata
    (if (and (= (car item) 42) (> (abs (cdr item)) 1e-9))
      (setq found T)
    )
  )
  found
)

(defun arqai:lwpoly-metrics (ename edata / obj closed area perim pts p1 p2)
  ;; Usa vlax-curve-* para respetar arcos (bulges) dentro de AutoCAD.
  (setq closed (arqai:lwpoly-closed-p edata))
  (setq area 0.0 perim 0.0)
  (setq obj (vl-catch-all-apply 'vlax-ename->vla-object (list ename)))
  (if (and obj (not (vl-catch-all-error-p obj)))
    (progn
      (setq perim (vl-catch-all-apply 'vlax-curve-getDistAtParam
                    (list obj (vlax-curve-getEndParam obj))))
      (if (vl-catch-all-error-p perim) (setq perim 0.0))
      (if closed
        (progn
          (setq area (vl-catch-all-apply 'vlax-curve-getArea (list obj)))
          (if (vl-catch-all-error-p area) (setq area 0.0))
        )
      )
    )
    (progn
      ;; Respaldo basico sin bulges si ActiveX no esta disponible.
      (setq pts (arqai:lwpoly-points edata))
      (while (cdr pts)
        (setq p1 (car pts) p2 (cadr pts))
        (setq perim (+ perim (distance p1 p2)))
        (setq pts (cdr pts))
      )
    )
  )
  (list closed (abs area) (abs perim))
)

(defun arqai:bbox-2d (pts / p x y minx miny maxx maxy)
  (if (null pts)
    nil
    (progn
      (setq minx (car (car pts)) maxx minx
            miny (cadr (car pts)) maxy miny)
      (foreach p (cdr pts)
        (setq x (car p) y (cadr p))
        (if (< x minx) (setq minx x))
        (if (> x maxx) (setq maxx x))
        (if (< y miny) (setq miny y))
        (if (> y maxy) (setq maxy y))
      )
      (list minx miny maxx maxy)
    )
  )
)

(defun arqai:pt-in-bbox-p (pt bbox)
  (and pt bbox
       (>= (car pt) (nth 0 bbox))
       (<= (car pt) (nth 2 bbox))
       (>= (cadr pt) (nth 1 bbox))
       (<= (cadr pt) (nth 3 bbox)))
)

(defun arqai:count-by-type-and-layer ( / ss i en ed etype lay types layers total)
  (setq types '() layers '() total 0)
  (setq ss (ssget "X"))
  (if ss
    (progn
      (setq total (sslength ss) i 0)
      (while (< i total)
        (setq en (ssname ss i)
              ed (entget en)
              etype (cdr (assoc 0 ed))
              lay (cdr (assoc 8 ed)))
        (if etype (setq types (arqai:assoc-inc etype types)))
        (if lay (setq layers (arqai:assoc-inc lay layers)))
        (setq i (1+ i))
      )
    )
  )
  (list total types layers)
)

(defun arqai:layer-inventory ( / layer-counts rec name color ltype flags status cnt out)
  (setq layer-counts (nth 2 (arqai:count-by-type-and-layer)))
  (setq out '() rec (tblnext "LAYER" T))
  (while rec
    (setq name (cdr (assoc 2 rec))
          color (cdr (assoc 62 rec))
          ltype (cdr (assoc 6 rec))
          flags (cdr (assoc 70 rec)))
    (if (not (numberp color)) (setq color 7))
    (if (not (numberp flags)) (setq flags 0))
    (setq status (cond
                   ((< color 0) "APAGADA")
                   ((= (logand 1 flags) 1) "CONGELADA")
                   ((= (logand 4 flags) 4) "BLOQUEADA")
                   (T "ACTIVA")
                 ))
    (setq cnt (cdr (assoc name layer-counts)))
    (if (not cnt) (setq cnt 0))
    (setq out (cons (list name status (abs color) (if ltype ltype "Continuous") cnt) out))
    (setq rec (tblnext "LAYER"))
  )
  (reverse out)
)

(defun arqai:collect-lwpolylines ( / ss i en ed handle lay pts bulge metrics closed area perim closed-list open-list)
  (setq closed-list '() open-list '())
  (setq ss (ssget "X" '((0 . "LWPOLYLINE"))))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq en (ssname ss i)
              ed (entget en)
              handle (cdr (assoc 5 ed))
              lay (cdr (assoc 8 ed))
              pts (arqai:lwpoly-points ed)
              bulge (arqai:lwpoly-has-bulge-p ed)
              metrics (arqai:lwpoly-metrics en ed)
              closed (nth 0 metrics)
              area (nth 1 metrics)
              perim (nth 2 metrics))
        (if closed
          (setq closed-list (cons (list handle lay (length pts) area perim bulge pts) closed-list))
          (setq open-list (cons (list handle lay (length pts) perim bulge) open-list))
        )
        (setq i (1+ i))
      )
    )
  )
  (list (reverse closed-list) (reverse open-list))
)

(defun arqai:collect-texts ( / ss i en ed pt txt lay handle out)
  (setq out '())
  (setq ss (ssget "X" '((0 . "TEXT,MTEXT"))))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq en (ssname ss i)
              ed (entget en)
              handle (cdr (assoc 5 ed))
              lay (cdr (assoc 8 ed))
              pt (cdr (assoc 10 ed))
              txt (cdr (assoc 1 ed)))
        (if (and pt txt)
          (setq out (cons (list handle lay txt (list (car pt) (cadr pt))) out))
        )
        (setq i (1+ i))
      )
    )
  )
  (reverse out)
)

(defun arqai:entity-signature (ed tol / etype lay p1 p2 k1 k2 pts sig p)
  (setq etype (cdr (assoc 0 ed))
        lay (cdr (assoc 8 ed)))
  (cond
    ((= etype "LINE")
     (setq p1 (cdr (assoc 10 ed))
           p2 (cdr (assoc 11 ed)))
     (if (and p1 p2)
       (progn
         (setq k1 (strcat (arqai:round-key (car p1) tol) ","
                          (arqai:round-key (cadr p1) tol))
               k2 (strcat (arqai:round-key (car p2) tol) ","
                          (arqai:round-key (cadr p2) tol)))
         (if (<= k1 k2)
           (strcat "LINE|" lay "|" k1 "|" k2)
           (strcat "LINE|" lay "|" k2 "|" k1)
         )
       )
       nil
     )
    )
    ((= etype "LWPOLYLINE")
     (setq pts (arqai:lwpoly-points ed))
     (setq sig (strcat "LWPOLYLINE|" lay "|" (if (arqai:lwpoly-closed-p ed) "C" "O")))
     (foreach p pts
       (setq sig (strcat sig "|" (arqai:round-key (car p) tol) ","
                         (arqai:round-key (cadr p) tol)))
     )
     sig
    )
    (T nil)
  )
)

(defun arqai:collect-duplicates (tol / ss i en ed handle lay sig seen dupes prev)
  (setq seen '() dupes '())
  (setq ss (ssget "X" '((0 . "LINE,LWPOLYLINE"))))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq en (ssname ss i)
              ed (entget en)
              handle (cdr (assoc 5 ed))
              lay (cdr (assoc 8 ed))
              sig (arqai:entity-signature ed tol))
        (if sig
          (progn
            (setq prev (assoc sig seen))
            (if prev
              (setq dupes (cons (list handle (cdr prev) (cdr (assoc 0 ed)) lay) dupes))
              (setq seen (cons (cons sig handle) seen))
            )
          )
        )
        (setq i (1+ i))
      )
    )
  )
  (reverse dupes)
)

;; -------------------------------------------------------------------------
;; Comandos publicos (ARQ-INFO .. ARQ-REPORT)
;; -------------------------------------------------------------------------

(defun c:ARQ-INFO ( / uinfo stats total types layers pair)
  (setq uinfo (arqai:insunits-info))
  (setq stats (arqai:count-by-type-and-layer))
  (setq total (nth 0 stats)
        types (nth 1 stats)
        layers (nth 2 stats))
  (princ "\n========================================")
  (princ "\n ARQ-AI - Resumen del dibujo (solo lectura)")
  (princ "\n========================================")
  (princ (strcat "\nArchivo: " (arqai:drawing-name)))
  (princ (strcat "\nVersion AutoCAD: " (getvar "ACADVER")))
  (princ (strcat "\n$INSUNITS: " (itoa (nth 0 uinfo)) " -> " (nth 2 uinfo) " (" (nth 1 uinfo) ")"))
  (if (not (nth 3 uinfo))
    (princ "\n[AVISO] Unidades desconocidas (unitless). Configure UNITS antes de usar areas.")
  )
  (princ (strcat "\nTotal entidades: " (itoa total)))
  (princ (strcat "\nCapas usadas: " (itoa (length layers))))
  (princ "\nEntidades por tipo:")
  (foreach pair types
    (princ (strcat "\n  - " (car pair) ": " (itoa (cdr pair))))
  )
  (princ "\n========================================\n")
  (princ)
)

(defun c:ARQ-LAYERS ( / inv row)
  (setq inv (arqai:layer-inventory))
  (princ "\n=== ARQ-AI - Inventario de capas ===")
  (princ "\nNombre | Estado | Color | TipoLinea | Entidades")
  (foreach row inv
    (princ (strcat "\n" (nth 0 row)
                   " | " (nth 1 row)
                   " | " (itoa (nth 2 row))
                   " | " (nth 3 row)
                   " | " (itoa (nth 4 row))))
  )
  (princ (strcat "\nTotal capas definidas: " (itoa (length inv)) "\n"))
  (princ)
)

(defun c:ARQ-AREAS ( / uinfo polys closed open-cnt row total-area)
  (setq uinfo (arqai:insunits-info))
  (setq polys (arqai:collect-lwpolylines))
  (setq closed (nth 0 polys)
        open-cnt (length (nth 1 polys))
        total-area 0.0)
  (princ "\n=== ARQ-AI - Cuadro de areas (LWPOLYLINE cerradas) ===")
  (princ (strcat "\nFuente: " (arqai:drawing-name)
                 " | Unidades: " (nth 1 uinfo)
                 " (codigo " (itoa (nth 0 uinfo)) ")"))
  (princ "\n[AVISO] Contorno cerrado NO equivale a ambiente ni a area util arquitectonica.")
  (if (null closed)
    (princ "\nNo se encontraron polilineas cerradas.")
    (progn
      (princ "\nHandle | Capa | Vertices | Area | Perimetro | Arcos")
      (foreach row closed
        (setq total-area (+ total-area (nth 3 row)))
        (princ (strcat "\n" (nth 0 row)
                       " | " (nth 1 row)
                       " | " (itoa (nth 2 row))
                       " | " (arqai:num-str (nth 3 row) 4) " " (nth 1 uinfo) "^2"
                       " | " (arqai:num-str (nth 4 row) 4) " " (nth 1 uinfo)
                       " | " (if (nth 5 row) "SI (bulge)" "NO")))
      )
      (princ (strcat "\nSuma geometrica de contornos cerrados: "
                     (arqai:num-str total-area 4) " " (nth 1 uinfo) "^2"
                     " (" (itoa (length closed)) " contornos)"))
    )
  )
  (if (> open-cnt 0)
    (princ (strcat "\nNota: " (itoa open-cnt) " polilinea(s) abierta(s) omitida(s). Use ARQ-OPEN."))
  )
  (princ "\n")
  (princ)
)

(defun c:ARQ-ROOMS ( / uinfo closed texts row bbox hits t-item)
  (setq uinfo (arqai:insunits-info))
  (setq closed (nth 0 (arqai:collect-lwpolylines)))
  (setq texts (arqai:collect-texts))
  (princ "\n=== ARQ-AI - Identificacion asistida de ambientes (solo lectura) ===")
  (princ (strcat "\nFuente: " (arqai:drawing-name) " | Unidades: " (nth 1 uinfo)))
  (princ "\nSolo se sugieren textos ubicados dentro del recuadro del contorno.")
  (princ "\nNO se modifican etiquetas ni se asume que todo contorno sea un ambiente.")
  (if (null closed)
    (princ "\nNo hay polilineas cerradas para revisar.")
    (foreach row closed
      (setq bbox (arqai:bbox-2d (nth 6 row))
            hits '())
      (foreach t-item texts
        (if (arqai:pt-in-bbox-p (nth 3 t-item) bbox)
          (setq hits (cons (nth 2 t-item) hits))
        )
      )
      (princ (strcat "\n- Handle " (nth 0 row)
                     " [" (nth 1 row) "] Area=" (arqai:num-str (nth 3 row) 2)
                     " " (nth 1 uinfo) "^2 -> "
                     (if hits
                       (strcat "Textos candidatos: " (apply 'strcat (mapcar '(lambda (s) (strcat "\"" s "\" ")) hits)))
                       "Sin textos candidatos dentro del contorno.")))
    )
  )
  (princ "\n")
  (princ)
)

(defun c:ARQ-OPEN ( / uinfo open-list row)
  (setq uinfo (arqai:insunits-info))
  (setq open-list (nth 1 (arqai:collect-lwpolylines)))
  (princ "\n=== ARQ-AI - Contornos abiertos (LWPOLYLINE) ===")
  (if (null open-list)
    (princ "\nSin polilineas abiertas detectadas.")
    (progn
      (princ "\nHandle | Capa | Vertices | Longitud")
      (foreach row open-list
        (princ (strcat "\n" (nth 0 row)
                       " | " (nth 1 row)
                       " | " (itoa (nth 2 row))
                       " | " (arqai:num-str (nth 3 row) 4) " " (nth 1 uinfo)))
      )
      (princ (strcat "\nTotal abiertas: " (itoa (length open-list))))
    )
  )
  (princ "\n")
  (princ)
)

(defun c:ARQ-DUP ( / dupes row)
  (setq dupes (arqai:collect-duplicates *ARQAI-TOL*))
  (princ "\n=== ARQ-AI - Posibles entidades duplicadas (solo lectura) ===")
  (princ (strcat "\nTolerancia de comparacion: " (arqai:num-str *ARQAI-TOL* 4) " unidades del dibujo"))
  (if (null dupes)
    (princ "\nSin posibles duplicados detectados en LINE / LWPOLYLINE.")
    (progn
      (princ "\nHandle | Coincide con | Tipo | Capa")
      (foreach row dupes
        (princ (strcat "\n" (nth 0 row)
                       " | " (nth 1 row)
                       " | " (nth 2 row)
                       " | " (nth 3 row)))
      )
      (princ (strcat "\nTotal posibles duplicados: " (itoa (length dupes))
                     " (revise manualmente antes de borrar en AutoCAD)."))
    )
  )
  (princ "\n")
  (princ)
)

(defun c:ARQ-EXPORT ( / fmt path uinfo polys closed open-list inv lines row idx)
  (initget "JSON CSV")
  (setq fmt (getkword "\nFormato de exportacion [JSON/CSV] <JSON>: "))
  (if (not fmt) (setq fmt "JSON"))
  (setq path (getfiled
               "Guardar exportacion ARQ-AI"
               (arqai:default-export-path (strcase fmt T))
               (strcase fmt T)
               1))
  (if (not path)
    (princ "\nExportacion cancelada.")
    (progn
      (setq uinfo (arqai:insunits-info)
            polys (arqai:collect-lwpolylines)
            closed (nth 0 polys)
            open-list (nth 1 polys)
            inv (arqai:layer-inventory)
            lines '())
      (if (= fmt "CSV")
        (progn
          (setq lines (list "handle,layer,status,vertex_count,area,perimeter,has_bulges,units,units_code"))
          (foreach row closed
            (setq lines (append lines (list
              (strcat (arqai:csv-escape (nth 0 row)) ","
                      (arqai:csv-escape (nth 1 row)) ",closed,"
                      (itoa (nth 2 row)) ","
                      (arqai:num-str (nth 3 row) 6) ","
                      (arqai:num-str (nth 4 row) 6) ","
                      (if (nth 5 row) "true" "false") ","
                      (arqai:csv-escape (nth 1 uinfo)) ","
                      (itoa (nth 0 uinfo))))))
          )
          (foreach row open-list
            (setq lines (append lines (list
              (strcat (arqai:csv-escape (nth 0 row)) ","
                      (arqai:csv-escape (nth 1 row)) ",open,"
                      (itoa (nth 2 row)) ",,"
                      (arqai:num-str (nth 3 row) 6) ","
                      (if (nth 4 row) "true" "false") ","
                      (arqai:csv-escape (nth 1 uinfo)) ","
                      (itoa (nth 0 uinfo))))))
          )
        )
        (progn
          (setq lines (list
            "{"
            (strcat "  \"source\": \"" (arqai:safe-json-str (arqai:drawing-name)) "\",")
            (strcat "  \"tool\": \"ARQ-AI AutoLISP\",")
            (strcat "  \"autocad_version\": \"" (arqai:safe-json-str (getvar "ACADVER")) "\",")
            (strcat "  \"units_code\": " (itoa (nth 0 uinfo)) ",")
            (strcat "  \"units\": \"" (nth 1 uinfo) "\",")
            (strcat "  \"units_known\": " (if (nth 3 uinfo) "true" "false") ",")
            (strcat "  \"tolerance\": " (arqai:num-str *ARQAI-TOL* 4) ",")
            "  \"disclaimer\": \"Contorno cerrado no equivale a ambiente ni area util.\","
            "  \"layers\": ["
          ))
          (setq idx 0)
          (foreach row inv
            (setq idx (1+ idx))
            (setq lines (append lines (list
              (strcat "    {\"name\": \"" (arqai:safe-json-str (nth 0 row))
                      "\", \"status\": \"" (nth 1 row)
                      "\", \"color\": " (itoa (nth 2 row))
                      ", \"linetype\": \"" (arqai:safe-json-str (nth 3 row))
                      "\", \"entity_count\": " (itoa (nth 4 row)) "}"
                      (if (< idx (length inv)) "," "")))))
          )
          (setq lines (append lines (list "  ]," "  \"closed_polylines\": [")))
          (setq idx 0)
          (foreach row closed
            (setq idx (1+ idx))
            (setq lines (append lines (list
              (strcat "    {\"handle\": \"" (arqai:safe-json-str (nth 0 row))
                      "\", \"layer\": \"" (arqai:safe-json-str (nth 1 row))
                      "\", \"vertex_count\": " (itoa (nth 2 row))
                      ", \"area\": " (arqai:num-str (nth 3 row) 6)
                      ", \"perimeter\": " (arqai:num-str (nth 4 row) 6)
                      ", \"has_bulges\": " (if (nth 5 row) "true" "false") "}"
                      (if (< idx (length closed)) "," "")))))
          )
          (setq lines (append lines (list "  ]," "  \"open_polylines_count\": " (itoa (length open-list)) "}")))
        )
      )
      (if (arqai:write-lines path lines)
        (princ (strcat "\nExportacion guardada en: " path "\n"))
        (princ (strcat "\n[ERROR] No se pudo escribir el archivo: " path "\n"))
      )
    )
  )
  (princ)
)

(defun c:ARQ-REPORT ( / path uinfo stats polys closed open-list dupes inv lines row)
  (setq path (getfiled
               "Guardar reporte de observaciones ARQ-AI"
               (arqai:default-export-path "txt")
               "txt"
               1))
  (if (not path)
    (princ "\nGeneracion de reporte cancelada.")
    (progn
      (setq uinfo (arqai:insunits-info)
            stats (arqai:count-by-type-and-layer)
            polys (arqai:collect-lwpolylines)
            closed (nth 0 polys)
            open-list (nth 1 polys)
            dupes (arqai:collect-duplicates *ARQAI-TOL*)
            inv (arqai:layer-inventory))
      (setq lines (list
        "ARQ-AI - REPORTE DE OBSERVACIONES (AUTOLISP / SOLO LECTURA)"
        "============================================================"
        (strcat "Archivo fuente: " (arqai:drawing-name))
        (strcat "Version AutoCAD: " (getvar "ACADVER"))
        (strcat "Unidades ($INSUNITS): " (itoa (nth 0 uinfo)) " - " (nth 2 uinfo) " (" (nth 1 uinfo) ")")
        (strcat "Tolerancia duplicados: " (arqai:num-str *ARQAI-TOL* 4))
        (strcat "Total entidades: " (itoa (nth 0 stats)))
        (strcat "Capas definidas: " (itoa (length inv)))
        (strcat "Polilineas cerradas: " (itoa (length closed)))
        (strcat "Polilineas abiertas: " (itoa (length open-list)))
        (strcat "Posibles duplicados: " (itoa (length dupes)))
        ""
        "ADVERTENCIA: Este reporte presenta observaciones geometricas."
        "No certifica normativa, no aprueba expedientes y no sustituye revision profesional."
        "Un contorno cerrado no equivale a un ambiente ni a area util arquitectonica."
      ))
      (if (not (nth 3 uinfo))
        (setq lines (append lines (list "" "[ADVERTENCIA] $INSUNITS es unitless: defina unidades con UNITS.")))
      )
      (if open-list
        (progn
          (setq lines (append lines (list "" "CONTORNOS ABIERTOS:")))
          (foreach row open-list
            (setq lines (append lines (list
              (strcat "  - Handle " (nth 0 row) " [" (nth 1 row) "] L="
                      (arqai:num-str (nth 3 row) 4) " " (nth 1 uinfo)))))
          )
        )
      )
      (if dupes
        (progn
          (setq lines (append lines (list "" "POSIBLES DUPLICADOS:")))
          (foreach row dupes
            (setq lines (append lines (list
              (strcat "  - Handle " (nth 0 row) " ~= " (nth 1 row)
                      " (" (nth 2 row) ", capa " (nth 3 row) ")"))))
          )
        )
      )
      (if (arqai:write-lines path lines)
        (princ (strcat "\nReporte guardado en: " path "\n"))
        (princ (strcat "\n[ERROR] No se pudo escribir el reporte: " path "\n"))
      )
    )
  )
  (princ)
)

(princ "\nARQ-AI AutoLISP cargado. Comandos: ARQ-INFO, ARQ-LAYERS, ARQ-AREAS, ARQ-ROOMS, ARQ-OPEN, ARQ-DUP, ARQ-EXPORT, ARQ-REPORT\n")
(princ)
