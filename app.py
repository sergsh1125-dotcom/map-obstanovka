                icon: L.divIcon({ className: 'leaflet-div-icon', html: "<span class='cbrn-military-lbl' style='font-size:13px;'>" + txt + "</span>" })
            }).addTo(map);
            tm.__cbrnType = 'text';
            tm.__cbrnText = txt;
            attachRemovalClick(tm, null);
            saveMapState();
        }
        return;
    }

    if (ellipseMode) {
        var inputL = prompt("Введіть загальну довжину зони розповсюдження L (у метрах):", "4000");
        if (!inputL) return;
        var totalLength = parseFloat(inputL);
        if (isNaN(totalLength) || totalLength <= 0) return;

        var rX = totalLength / 2.0;
        var windFromDeg = parseFloat(document.getElementById('windInput').value) || 0;
        var windSpeed = parseFloat(document.getElementById('windSpeedInput').value) || 0;
        var widthFactor = windSpeed <= 1.5 ? 0.40 : (windSpeed <= 4.0 ? 0.25 : 0.15);
        var rY = rX * widthFactor;

        var shapes = [
            { radiusX: rX * 1.0, radiusY: rY * 1.0, level: "AEGL-1", color: "#ffcc00", opacity: 0.25 },
            { radiusX: rX * 0.6, radiusY: rY * 0.6, level: "AEGL-2", color: "#ff9900", opacity: 0.40 },
            { radiusX: rX * 0.3, radiusY: rY * 0.3, level: "AEGL-3", color: "#cc0000", opacity: 0.65 }
        ];
        renderAeglGroup(e.latlng, shapes, windFromDeg, windSpeed);
        clearModes();
    }
});

function renderAeglGroup(ellipseCenter, shapes, windFromDeg, windSpeed) {
    shapes.sort(function(a, b) { return b.radiusX - a.radiusX; });
    var blowToRad = ((windFromDeg + 180) % 360) * Math.PI / 180.0;
    var cosLat = Math.cos(ellipseCenter.lat * Math.PI / 180.0);

    shapes.forEach(function(s) {
        var points = [];
        for (var i = 0; i <= 64; i++) {
            var angle = (i / 64.0) * 2.0 * Math.PI;
            var x = s.radiusY * Math.cos(angle);
            var y = s.radiusX * Math.sin(angle);
            var rotatedDx = x * Math.cos(blowToRad) + (y + s.radiusX) * Math.sin(blowToRad);
            var rotatedDy = -x * Math.sin(blowToRad) + (y + s.radiusX) * Math.cos(blowToRad);
            points.push([ellipseCenter.lat + rotatedDy / 111320.0, ellipseCenter.lng + rotatedDx / (111320.0 * cosLat)]);
        }
        var poly = L.polygon(points, { color: 'black', weight: 1, fillColor: s.color, fillOpacity: s.opacity }).addTo(map);
        var infoTxt = "<b>" + s.level + "</b><br>Довжина зони: " + Math.round(s.radiusX * 2) + " м<br>Ширина: " + Math.round(s.radiusY * 2) + " м<br>Вітер (звідки): " + windFromDeg + "°, " + windSpeed + " м/с";
        poly.__cbrnType = 'polygon';
        poly.__cbrnLabel = infoTxt;
        poly.bindTooltip(infoTxt, { permanent: false, direction: 'center' });
