-- Versão anterior (histórico simples de 5 temporadas, pesos iguais). Guardada para voltar atrás se preciso.
CREATE OR REPLACE FUNCTION public.politica_json()
 RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO 'public'
AS $function$
  with velhos as (
    select bettor, league, band, n, staked, lucro from public.segmentos('v2', '9999') where n >= 20 and (roi_post > -0.01 and z > 0.5)),
  novos as (
    select f.bettor, f.league, f.band, sum(f.n)::int n, sum(f.n)*20.0 staked, sum(f.lucro)*20 lucro
    from fut_bt f join (values ('wakabayashi',.6),('gouenji',.55),('endou',.5),('misaki',.4),('chigiri',.4)) v(b,p) on f.bettor=v.b and f.param=v.p
    where f.run='f1' and f.league in ('epl','la_liga','serie_a','ligue_1','bundesliga','mls','brasileirao','primeira','eredivisie')
    group by 1,2,3),
  novos_ok as (select * from novos where n >= 20 and (lucro/20 - 0.03*60)/(n+60) > -0.01
     and (lucro/staked) / ((case band when 'a' then .55 when 'b' then .87 when 'c' then 1.18 when 'd' then 1.67 else 2.45 end)/sqrt(n)) > 0.5),
  todos as (select * from velhos union all select * from novos_ok)
  select coalesce(jsonb_object_agg(bettor, segs), '{}'::jsonb) from (
    select bettor, jsonb_agg(jsonb_build_array(league, band, n, round(staked), round(lucro))) segs from todos group by bettor) x;
$function$;
