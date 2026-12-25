import { useEffect, useMemo, useState } from "react"
import { CircleMarker, GeoJSON, MapContainer, Polyline, Popup, useMap } from "react-leaflet"
import { feature } from "topojson-client"
import type { Topology } from "topojson-specification"
import world from "world-atlas/countries-110m.json"
import "leaflet/dist/leaflet.css"
import { LocateFixed } from "lucide-react"
import { Button } from "./ui"
import type { Row } from "../lib/api"

const topology = world as unknown as Topology
const countries = feature(topology, topology.objects.countries)
const landStyle = { color: "#bacdd0", weight: .8, fillColor: "#f5f7f3", fillOpacity: 1 }
type Point = [number, number]

function MapExtent({ points }: { points: Point[] }) {
  const map = useMap()
  useEffect(() => {
    if (points.length) map.fitBounds(points, { padding: [24, 24], maxZoom: 6 })
  }, [map, points])
  return <div className="map-reset"><Button variant="outline" size="icon" aria-label="Reset map extent"
    onClick={() => map.fitBounds(points, { padding: [24, 24], maxZoom: 6 })}><LocateFixed size={16} /></Button></div>
}

export function LaneMap({ routes, locations }: { routes: Row[]; locations: Row[] }) {
  const [lanes, setLanes] = useState(true)
  const [selected, setSelected] = useState<Row | null>(null)
  const locationsWithCoordinates = useMemo(() => locations.filter(r => typeof r.lat === "number" && typeof r.lon === "number"), [locations])
  const points = useMemo(() => locationsWithCoordinates.map(r => [Number(r.lat), Number(r.lon)] as Point), [locationsWithCoordinates])
  const byId = useMemo(() => new Map(locationsWithCoordinates.map(r => [String(r.location_id), r])), [locationsWithCoordinates])
  if (!points.length) return <div className="state-box">Location evidence unavailable.</div>
  return <div className="lane-map">
    <div className="map-controls"><button className={"map-toggle " + (lanes ? "selected" : "")} onClick={() => setLanes(!lanes)}>
      Estimated lanes {lanes ? "on" : "off"}</button></div>
    <MapContainer center={[22, 76]} zoom={4} scrollWheelZoom={false} className="leaflet-lane-map">
      <GeoJSON data={countries} style={landStyle} interactive={false} />
      {lanes && routes.map(r => {
        const a = byId.get(String(r.origin_location_id)), b = byId.get(String(r.destination_location_id))
        if (!a || !b) return null
        return <Polyline key={String(r.route_id)} positions={[[Number(a.lat), Number(a.lon)], [Number(b.lat), Number(b.lon)]]}
          pathOptions={{ color: "#007f82", weight: 1.6, opacity: .55 }} />
      })}
      {locationsWithCoordinates.map(p => <CircleMarker key={String(p.location_id)} center={[Number(p.lat), Number(p.lon)]}
        radius={p.type === "PLANT" ? 7 : 4} pathOptions={{ color: "#fff", weight: 1.5,
          fillColor: p.type === "PLANT" ? "#102b38" : "#007f82", fillOpacity: 1 }}
        eventHandlers={{ click: () => setSelected(p) }}>
        <Popup><strong>{String(p.name)}</strong><br />{String(p.lat)}, {String(p.lon)}</Popup>
      </CircleMarker>)}
      <MapExtent points={points} />
    </MapContainer>
    <div className="map-caption">{selected ? String(selected.name) + " · " + selected.lat + ", " + selected.lon :
      "Simulated locations · Estimated lanes · Natural Earth boundaries"}</div>
  </div>
}
