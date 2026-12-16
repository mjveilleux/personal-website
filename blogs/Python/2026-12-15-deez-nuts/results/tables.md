2850 fits, 57 models. Error is the average Wasserstein-1 distance over parameters, in reference sds.

| Method | Typical error | Typical speedup | Fits badly off | Models ever badly off |
| --- | --- | --- | --- | --- |
| Full NUTS | 0.03 | 1x | 1.8% (10 of 570) | 4 of 57 |
| Short NUTS | 0.13 | 8x | 17.2% (98 of 570) | 16 of 57 |
| Tiny NUTS | 0.19 | 17x | 32.8% (187 of 570) | 24 of 57 |
| Pathfinder | 0.06 | 13x | 11.4% (65 of 570) | 9 of 57 |
| Variational | 0.82 | 15x | 82.3% (469 of 570) | 52 of 57 |

Error of perfect independent draws: 100 draws 0.122, 200 draws 0.088, 4,000 draws 0.016

Does the method know it failed? Fits that gave an answer:

| Method | Alarm | Bad fits caught | Fits that passed | Bad fits among them |
| --- | --- | --- | --- | --- |
| Full NUTS | R-hat over 1.1 | 4 of 9 | 564 of 569 | 5 |
| Short NUTS | R-hat over 1.1 | 90 of 97 | 395 of 569 | 7 |
| Tiny NUTS | R-hat over 1.1 | 176 of 186 | 260 of 569 | 10 |
| Pathfinder | Pareto k over 0.7 | 46 of 53 | 362 of 558 | 7 |

Seeds badly off, out of 10, with the parameter most often worst:

| Model | Full NUTS | Short NUTS | Tiny NUTS | Pathfinder | Variational |
| --- | --- | --- | --- | --- | --- |
| Rate_1_data-Rate_1_model | 0 | 0 | 0 | 0 | 2 (2 no answer) |
| Rate_3_data-Rate_3_model | 0 | 0 | 0 | 0 | 1 (1 no answer) |
| arK-arK | 0 | 0 | 0 | 0 | 10 [alpha] |
| arma-arma11 | 3 [sigma] | 3 [mu] | 6 [sigma] | 0 | 10 (3 no answer) [sigma] |
| bball_drive_event_0-hmm_drive_0 | 1 [lambda[2]] | 7 [lambda[2]] | 8 [lambda[2]] | 0 | 6 (1 no answer) [lambda[2]] |
| bball_drive_event_1-hmm_drive_1 | 0 | 0 | 10 [theta2[2]] | 0 | 10 (1 no answer) [phi[2]] |
| diamonds-diamonds | 0 | 3 [b[22]] | 10 [sigma] | 10 [b[22]] | 10 (2 no answer) [b[22]] |
| dogs-dogs | 0 | 0 | 0 | 0 | 10 [beta[2]] |
| earnings-earn_height | 0 | 10 [beta[1]] | 10 [beta[2]] | 10 (10 no answer) | 10 (2 no answer) [sigma] |
| earnings-log10earn_height | 0 | 9 [sigma] | 10 [sigma] | 0 | 10 [sigma] |
| earnings-logearn_height | 0 | 6 [beta[1]] | 10 [sigma] | 0 | 10 [sigma] |
| earnings-logearn_height_male | 0 | 6 [beta[1]] | 10 [sigma] | 0 | 10 (3 no answer) [beta[2]] |
| earnings-logearn_interaction | 0 | 5 [beta[4]] | 10 [sigma] | 0 | 10 (1 no answer) [sigma] |
| earnings-logearn_interaction_z | 0 | 0 | 2 [beta[2]] | 0 | 7 (1 no answer) [sigma] |
| earnings-logearn_logheight_male | 0 | 0 | 0 | 0 | 10 (1 no answer) [beta[1]] |
| eight_schools-eight_schools_noncentered | 0 | 0 | 0 | 3 [mu] | 1 [theta[6]] |
| garch-garch11 | 0 | 0 | 0 | 0 | 6 [alpha0] |
| gp_pois_regr-gp_pois_regr | 0 | 0 | 0 | 10 [rho] | 10 (2 no answer) [rho] |
| hmm_example-hmm_example | 0 | 0 | 0 | 0 | 9 [mu[2]] |
| hudson_lynx_hare-lotka_volterra | 1 (1 no answer) | 6 (1 no answer) [z_init[2]] | 6 (1 no answer) [z_init[2]] | 1 [sigma[1]] | 10 (3 no answer) [z_init[2]] |
| kidiq-kidscore_interaction | 0 | 4 [beta[2]] | 9 [beta[2]] | 0 | 10 (2 no answer) [beta[2]] |
| kidiq-kidscore_momhs | 0 | 0 | 6 [beta[2]] | 0 | 10 (1 no answer) [sigma] |
| kidiq-kidscore_momhsiq | 0 | 0 | 0 | 0 | 10 (3 no answer) [beta[3]] |
| kidiq-kidscore_momiq | 0 | 0 | 3 [beta[2]] | 0 | 10 (2 no answer) [sigma] |
| kidiq_with_mom_work-kidscore_interaction_c | 0 | 0 | 7 [beta[1]] | 0 | 10 (4 no answer) [beta[1]] |
| kidiq_with_mom_work-kidscore_interaction_c2 | 0 | 0 | 10 [beta[1]] | 0 | 9 (3 no answer) [beta[1]] |
| kidiq_with_mom_work-kidscore_interaction_z | 0 | 0 | 0 | 0 | 9 (4 no answer) [sigma] |
| kidiq_with_mom_work-kidscore_mom_work | 0 | 0 | 0 | 0 | 10 (4 no answer) [sigma] |
| kilpisjarvi_mod-kilpisjarvi | 0 | 10 [alpha] | 10 [sigma] | 10 (2 no answer) [alpha] | 10 (1 no answer) [sigma] |
| low_dim_gauss_mix-low_dim_gauss_mix | 0 | 0 | 3 [sigma[2]] | 0 | 9 [mu[2]] |
| mcycle_gp-accel_gp | 0 | 3 [Intercept] | 8 [Intercept] | 10 [lscale_sigma_1] | 10 (4 no answer) [sdgp_1] |
| mesquite-logmesquite | 0 | 0 | 0 | 0 | 10 [beta[2]] |
| mesquite-logmesquite_logva | 0 | 0 | 0 | 0 | 10 [beta[3]] |
| mesquite-logmesquite_logvas | 0 | 0 | 0 | 0 | 10 [beta[2]] |
| mesquite-logmesquite_logvash | 0 | 0 | 0 | 0 | 10 [beta[2]] |
| mesquite-mesquite | 0 | 1 [beta[4]] | 7 [beta[1]] | 1 [beta[5]] | 10 (3 no answer) [sigma] |
| nes1972-nes | 0 | 0 | 0 | 0 | 10 [beta[1]] |
| nes1976-nes | 0 | 0 | 0 | 0 | 10 (1 no answer) [sigma] |
| nes1980-nes | 0 | 0 | 0 | 0 | 10 [sigma] |
| nes1984-nes | 0 | 0 | 0 | 0 | 10 (1 no answer) [sigma] |
| nes1988-nes | 0 | 0 | 0 | 0 | 10 (2 no answer) [beta[1]] |
| nes1992-nes | 0 | 0 | 0 | 0 | 10 (2 no answer) [sigma] |
| nes1996-nes | 0 | 0 | 0 | 0 | 10 (1 no answer) [sigma] |
| nes2000-nes | 0 | 0 | 0 | 0 | 10 [sigma] |
| nes_logit_data-nes_logit_model | 0 | 0 | 0 | 0 | 10 [beta[1]] |
| one_comp_mm_elim_abs-one_comp_mm_elim_abs | 5 [K_m] | 9 [K_m] | 9 [K_m] | 10 [V_m] | 10 [sigma] |
| radon_all-radon_pooled | 0 | 0 | 0 | 0 | 10 [sigma_y] |
| radon_mn-radon_pooled | 0 | 0 | 0 | 0 | 8 [sigma_y] |
| sblrc-blr | 0 | 8 [sigma] | 10 [sigma] | 0 | 10 (1 no answer) [sigma] |
| sblri-blr | 0 | 8 [sigma] | 10 [sigma] | 0 | 10 (1 no answer) [sigma] |
| wells_data-wells_dist | 0 | 0 | 3 [beta[1]] | 0 | 10 [beta[2]] |
| wells_data-wells_dist100_model | 0 | 0 | 0 | 0 | 2 [alpha] |

Typical seconds, full NUTS: median 1.32 s
