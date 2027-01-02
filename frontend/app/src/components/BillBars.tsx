import type { EChartsCoreOption } from 'echarts/core';
import { BarChart, LineChart } from 'echarts/charts';
import { GridComponent, TooltipComponent } from 'echarts/components';
import * as echarts from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import { Flex, Text } from '@radix-ui/themes';
import { useEffect, useRef } from 'react';

echarts.use([BarChart, LineChart, GridComponent, TooltipComponent, CanvasRenderer]);

// A canvas cannot read the colour variables of the page.
const INK = '#60646c', LINE = '#e0e1e6', SURFACE = '#ffffff';
const ROW_HEIGHT = 30;
// Long names take up to three lines beside a narrow chart.
const NARROW = 500, NARROW_ROW_HEIGHT = 44;
const PERIOD_HEIGHT = 320;

export interface BarSeries { name: string; color: string; values: number[] }
interface Props {
  label: string;
  categories: string[];
  series: BarSeries[];
  /** Columns or lines in order of time, instead of one row per category. */
  periods: boolean;
  /** Parts that exclude each other are stacked on one row. */
  stacked: boolean;
}

export function BillBars({ label, categories, series, periods, stacked }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const many = series.length > 1;

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;
    const fit = () => {
      const row = (element.clientWidth < NARROW ? NARROW_ROW_HEIGHT : ROW_HEIGHT) + (many && !stacked ? series.length * 6 : 0);
      element.style.height = `${periods ? PERIOD_HEIGHT : categories.length * row + 40}px`;
    };
    fit();
    const chart = echarts.init(element);
    const names = {
      type: 'category', data: categories, axisTick: { show: false },
      axisLine: { lineStyle: { color: LINE } },
    };
    const amounts = {
      type: 'value', minInterval: 1, axisLabel: { color: INK, hideOverlap: true },
      splitLine: { lineStyle: { color: LINE } }, splitNumber: 4,
    };
    const draw = () => {
      const rows = {
        ...names, inverse: true,
        axisLabel: { color: INK, fontSize: 11, lineHeight: 13, width: Math.min(element.clientWidth * 0.38, 250), overflow: 'break' },
      };
      const option: EChartsCoreOption = {
        animation: false,
        grid: { top: 12, right: 20, bottom: 8, left: 4, containLabel: true },
        tooltip: {
          trigger: 'axis', confine: true, axisPointer: { type: periods && many ? 'line' : 'shadow' },
          valueFormatter: (value: unknown) => Number(value).toLocaleString(),
        },
        xAxis: periods ? { ...names, axisLabel: { color: INK, hideOverlap: true } } : amounts,
        yAxis: periods ? amounts : rows,
        series: series.map(({ name, color, values }) => periods && many
          ? { name, type: 'line', color, data: values, showSymbol: false, symbolSize: 8, lineStyle: { width: 2 } }
          : {
            name, type: 'bar', color, data: values, stack: stacked ? 'all' : undefined,
            barMaxWidth: 20, barCategoryGap: '25%',
            itemStyle: stacked && many
              ? { borderColor: SURFACE, borderWidth: 0.5 }
              : { borderRadius: periods ? [4, 4, 0, 0] : [0, 4, 4, 0] },
          }),
      };
      chart.setOption(option, true);
    };
    draw();
    const observer = new ResizeObserver(() => { fit(); chart.resize(); draw(); });
    observer.observe(element);
    return () => { observer.disconnect(); chart.dispose(); };
  }, [categories, series, periods, stacked, many]);

  return (
    <div>
      {many ? (
        <Flex wrap="wrap" gap="2" mb="2" aria-hidden="true">
          {series.map(({ name, color }) => (
            <Text size="1" key={name} className="chart-key"><span style={{ background: color }} />{name}</Text>
          ))}
        </Flex>
      ) : null}
      <div ref={containerRef} role="img" aria-label={label} style={{ width: '100%' }} />
    </div>
  );
}
