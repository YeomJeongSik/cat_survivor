import math
import unittest
from types import SimpleNamespace
from game.skill_tree import ROOT, ICONS, positions, links, wrap_pixels, detail_layout
from game.skills import CATALOG


class SkillTreeLayoutTests(unittest.TestCase):
    def test_details_explain_effect_before_current_and_next_rank(self):
        art=SimpleNamespace(text_width=lambda text,size:len(text)*size*.8)
        compact=lambda text:''.join(text.split())
        for nodes in CATALOG.values():
            definitions={n['id']:n for n in nodes}
            for node in nodes:
                for rank in (0,1,len(node['levels'])):
                    with self.subTest(skill=node['id'],rank=rank):
                        text=compact(''.join(row[0] for row in detail_layout(art,node,rank,definitions)))
                        current=node['levels'][rank-1] if rank else '아직 배우지 않음'
                        self.assertIn(compact('현재'+current),text)
                        self.assertLess(text.index(compact(node['description'])),text.index('현재'))
                        if rank<len(node['levels']):
                            self.assertIn(compact('강화 후'+node['levels'][rank]),text)
                        else:
                            self.assertNotIn('강화후',text)
                            self.assertIn('최대단계입니다.',text)

    def test_wrapping_respects_variable_glyph_width_and_keeps_all_content(self):
        measure=lambda text,size:sum(15 if c=='W' else 12 if ord(c)>127 else 4 for c in text)
        text='WWW 좁은 글자와 긴한글단어도잘리지않도록확인'
        lines=wrap_pixels(text,14,80,measure)
        self.assertTrue(all(measure(line,14)<=80 for line in lines))
        self.assertEqual(''.join(lines).replace(' ',''),text.replace(' ',''))
    def test_all_nodes_are_visible_distinct_and_have_icons(self):
        for key,nodes in CATALOG.items():
            points=positions(key)
            self.assertEqual(set(points),{n['id'] for n in nodes})
            self.assertTrue(set(points)<=set(ICONS))
            for x,y in points.values():
                self.assertTrue(304<=x<=921 and 70<=y<=550)
            values=[ROOT,*points.values()]
            for i,a in enumerate(values):
                for b in values[i+1:]:self.assertGreaterEqual(math.dist(a,b),52)

    def test_graph_includes_every_prerequisite_without_changing_conditions(self):
        for key,nodes in CATALOG.items():
            graph=links(key)
            for n in nodes:
                incoming={parent:level for parent,child,level in graph if child==n['id']}
                self.assertEqual(incoming,n['parents'] or {'root':0})
        self.assertEqual(len([e for e in links('ninja') if e[1]=='reset']),10)


if __name__=='__main__':unittest.main()
