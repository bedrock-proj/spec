// The approximate transcendental instructions: the result that the implementation gives inside the domain of an
// accuracy contract (FPTRANSA Common Model chapter).

$[sail_helper "Approximations"]
val quarter_pi : unit -> real
function quarter_pi() =
  to_real(7853981633974483096156608458198757210493) / to_real(10000000000000000000000000000000000000000)

// The results that the implementation gives inside the contract domains, each with its contract ID. A scenario sets
// them; the low bits of a result are the result in the format of the operation.
register fptransa_results : list((int, bits(64))) = [||]

val fptransa_result_of : (int, list((int, bits(64)))) -> bits(64)
function fptransa_result_of(contract, results) = match results {
  [||] => {
    assert(false, "the implementation gives a result for each contract");
    sail_zeros(64)
  },
  (id, result) :: rest => if id == contract then result else fptransa_result_of(contract, rest),
}

$[sail_helper "Approximations"]
val fptransa_approximation : forall 'n, 'n in {32, 64}. (int, bits('n)) -> bits('n)
function fptransa_approximation(contract, source) = {
  let result = fptransa_result_of(contract, fptransa_results)[length(source) - 1 .. 0];
  assert(not(fp_is_nan(result) | fp_is_infinite(result)), "a result inside a contract domain is finite");
  result
}
