val main : unit -> unit
function main() = {
  assert(implementation_is_valid(), "the configuration describes an implementation");
  scenario_ADD();
  scenario_Jcc();
  scenario_CALL();
  scenario_CMPXCHG();
  scenario_WRCR();
  scenario_FADD();
  scenario_FMADD();
  scenario_VZIPLO();
  print_endline(concat_str("scenario failures: ", dec_str(scenario_failures)));
  assert(scenario_failures == 0, "every scenario passes")
}
