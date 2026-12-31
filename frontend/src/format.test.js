import {describe,it,expect} from 'vitest'
import {formatDate,formatPercent,countLabel} from './format'
describe('display values',()=>{
 it('does not fabricate absent metrics',()=>{expect(formatPercent(null)).toBe('—');expect(countLabel(null,'records')).toBe('Not enough data')})
 it('preserves zero values',()=>{expect(formatPercent(0)).toBe('0.0%');expect(countLabel(0,'records')).toBe('0 records')})
 it('handles timestamps safely',()=>{expect(formatDate(null)).toBe('Not recorded');expect(formatDate('nonsense')).toBe('Unknown date')})
})
