// The parts of Apache ECharts (Apache-2.0) the live-data blocks use, and no
// more. Import this module only with import(), as useChart does, so pages
// without a chart don't download it.
import { init, use } from 'echarts/core'
import { BarChart, GaugeChart, LineChart } from 'echarts/charts'
import {
  AriaComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
} from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

use([
  BarChart,
  GaugeChart,
  LineChart,
  AriaComponent,
  GridComponent,
  LegendComponent,
  MarkLineComponent,
  TooltipComponent,
  SVGRenderer,
])

export { init }
