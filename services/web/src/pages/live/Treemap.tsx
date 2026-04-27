import { Box, Flex, Spinner, Text } from "@chakra-ui/react";
import { hierarchy, treemap, treemapSquarify } from "d3-hierarchy";
import { ParentSize } from "@visx/responsive";
import { useEffect, useMemo, useState } from "react";
import { pctChangeColor, readableTextColor } from "./util/colorScale";
import type { Tile } from "./state/treemap";

const STALE_MS = 60_000;
const STALE_TICK_MS = 5_000;

interface Props {
  tiles: Tile[];
  lastEventTs: number | null;
}

export function Treemap({ tiles, lastEventTs: _lastEventTs }: Props) {
  // Wall-clock tick so tiles dim after STALE_MS even during quiet periods,
  // independent of universe event activity (spec §9 mandates Date.now()-based
  // staleness, not lastEventTs-based). Re-renders fire every STALE_TICK_MS.
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), STALE_TICK_MS);
    return () => clearInterval(t);
  }, []);

  if (tiles.length === 0) {
    return (
      <Flex h="100%" align="center" justify="center" gap={3}>
        <Spinner />
        <Text color="fg.muted">Waiting for first bars…</Text>
      </Flex>
    );
  }
  return (
    <Box h="100%" position="relative">
      <ParentSize>
        {({ width, height }) =>
          width > 0 && height > 0 ? (
            <TreemapSvg tiles={tiles} width={width} height={height} now={now} />
          ) : null
        }
      </ParentSize>
    </Box>
  );
}

function TreemapSvg({
  tiles,
  width,
  height,
  now,
}: {
  tiles: Tile[];
  width: number;
  height: number;
  now: number;
}) {
  const layout = useMemo(() => {
    type Node = { children: Tile[] } | Tile;
    const root = hierarchy<Node>({ children: tiles })
      .sum((d) => ("dollarVolumeSession" in d ? d.dollarVolumeSession : 0))
      .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));

    return treemap<Node>()
      .tile(treemapSquarify)
      .size([width, height])
      .paddingInner(1)(root);
  }, [tiles, width, height]);

  return (
    <svg width={width} height={height}>
      {layout.leaves().map((node) => {
        const t = node.data as Tile;
        const w = node.x1 - node.x0;
        const h = node.y1 - node.y0;
        const fill = pctChangeColor(t.pctChange);
        const stale = now - t.lastBarTs > STALE_MS;
        const text = readableTextColor(fill);
        const showPct = w >= 80 && h >= 40;
        const showTicker = w >= 40 && h >= 24;
        return (
          <g
            key={t.ticker}
            transform={`translate(${node.x0},${node.y0})`}
            opacity={stale ? 0.5 : 1}
          >
            <rect width={w} height={h} fill={fill} />
            {showTicker && (
              <text
                x={6}
                y={16}
                fontSize={showPct ? 14 : 10}
                fontWeight={700}
                fill={text}
              >
                {t.ticker}
              </text>
            )}
            {showPct && (
              <text x={6} y={32} fontSize={12} fill={text}>
                {`${(t.pctChange * 100).toFixed(2)}%`}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}
