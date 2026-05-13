
I want to buld a tool to convert the csv data to json campaign I can feed to merkl.xyz as weekly campaing.


1. a python app, use uv and .venv, if needed
2. read config.json
3. read data from 'lending markets on optimisme grant - WBTC_USDC Lending Market.csv'. we will have 3 of theses csv, one for each market. they are very simlar, but may have different cellnumbers for similar content. 

use this input to dedect the right filds, but use the value from the files, not this ones
OP supply

8,608.3
10,330
9,297
8,367
...

op reward

6,985.4
8,382.5
10,059.0
9,053.1
..

4. I will have campaign for 3 different markets.
5. Every market has a supply config and a borrow config for each epoch
6. one epoche is 7 days
7. we run 8 epochs, so 8 weeks
8. if you find keys in the templte which have the same keys in the config overwrit them in the final 
9. templates are in the templates folder
10. use output folder for the .json you generate
11. invent a good naming for the .json files
12. use the template and generate a json file for each epoch for each market. 
13. make sure every weekly campaing starts directly after each other. the ones final timestamp is the next start timestemp. overlapp is okey.  
14. ingore folder "leftover" for now
